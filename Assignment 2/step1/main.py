#!/usr/bin/env python3
"""
OCR and cleaning pipeline for Assignment 2 — Vectors & Language Modeling

This script will walk the input folders (by default:
  - "shariah court judgements"
  - "supreme court judgements"
convert PDF pages to images (if needed), run Tesseract OCR on each image,
clean & tokenize the resulting text, and write cleaned text files to an
output `processed/` directory preserving the input folder structure.

Notes:
 - Requires Tesseract (system install) and poppler (for PDF => images) when
   processing PDFs. See README.md for installation hints on Windows.
 - This script is defensive: if dependencies are missing it will print a
   warning and skip OCR for affected files, but still attempt to process other
   files.
"""

from pathlib import Path
import argparse
import sys
import re
import json
from typing import List

try:
    from PIL import Image
except Exception:
    Image = None

try:
    import pytesseract
except Exception:
    pytesseract = None

try:
    from pdf2image import convert_from_path
except Exception:
    convert_from_path = None

try:
    import PyPDF2
except Exception:
    PyPDF2 = None

from tqdm import tqdm


def find_files(directories: List[Path], exts=None):
    if exts is None:
        exts = {'.pdf', '.png', '.jpg', '.jpeg', '.tif', '.tiff'}
    for d in directories:
        if not d.exists():
            continue
        for p in d.rglob('*'):
            if p.is_file() and p.suffix.lower() in exts:
                yield p


def ocr_image(image, lang: str = 'eng') -> str:
    if pytesseract is None:
        raise RuntimeError('pytesseract not installed or not importable')
    return pytesseract.image_to_string(image, lang=lang)


def extract_text_from_pdf(path: Path):
    """Try to extract embedded text from a PDF using PyPDF2.
    Returns a list of per-page texts (may be empty list on failure).
    """
    if PyPDF2 is None:
        return []
    try:
        with open(path, 'rb') as fh:
            reader = PyPDF2.PdfReader(fh)
            parts = []
            for page in reader.pages:
                try:
                    txt = page.extract_text() or ''
                except Exception:
                    txt = ''
                parts.append(txt)
            return parts
    except Exception:
        return []


def ocr_pdf(path: Path, lang: str = 'eng'):
    """Return tuple (raw_text, page_texts).
    page_texts is a list of strings (one per page). raw_text is the concatenation.
    """
    # First try to extract embedded/selectable text without OCR
    page_texts = extract_text_from_pdf(path)
    if page_texts:
        raw = '\n'.join(page_texts)
        return raw, page_texts

    if convert_from_path is None:
        raise RuntimeError('pdf2image.convert_from_path not available (install pdf2image and poppler)')
    # Convert PDF to images (uses poppler's pdftoppm under the hood)
    images = convert_from_path(str(path))
    texts = []
    for img in images:
        texts.append(ocr_image(img, lang=lang))
    raw = '\n'.join(texts)
    return raw, texts


def ocr_file(path: Path, lang: str = 'eng'):
    suffix = path.suffix.lower()
    if suffix == '.pdf':
        return ocr_pdf(path, lang=lang)
    else:
        if Image is None:
            raise RuntimeError('Pillow not available to open images')
        img = Image.open(path)
        txt = ocr_image(img, lang=lang)
        return txt, [txt]


_non_printable = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f]')
_multi_space = re.compile(r'\s{2,}')
_page_num = re.compile(r'(^|\s)page\s+\d+($|\s)', flags=re.IGNORECASE)


def detect_header_footer(page_texts: list, top_n: int = 3, bottom_n: int = 3, threshold: float = 0.5):
    """Detect repeated header/footer lines across pages.
    Returns set of lines to remove.
    Heuristic: collect top_n and bottom_n lines from each page (normalized) and
    mark those that occur in >= threshold fraction of pages.
    """
    page_count = len(page_texts)
    if page_count == 0:
        return set()
    counts = {}

    def normalize_line(s):
        s = s.strip()
        s = re.sub(r'\s+', ' ', s)
        return s

    for pt in page_texts:
        lines = [normalize_line(l) for l in pt.splitlines() if l.strip()]
        tops = lines[:top_n]
        bots = lines[-bottom_n:] if len(lines) >= bottom_n else []
        seen = set(tops + bots)
        for line in seen:
            if not line:
                continue
            counts[line] = counts.get(line, 0) + 1

    remove = set()
    for line, cnt in counts.items():
        if cnt / page_count >= threshold:
            remove.add(line)
    # also add generic page number patterns
    remove.add('page')
    return remove


def clean_pages(page_texts: list):
    """Remove detected headers/footers and normalize text across pages.
    Returns (cleaned_text, removed_lines_list).
    """
    if not page_texts:
        return '', []
    remove_lines = detect_header_footer(page_texts)

    cleaned_pages = []
    for pt in page_texts:
        lines = [l.strip() for l in pt.splitlines()]
        kept = []
        for l in lines:
            nl = re.sub(r'\s+', ' ', l).strip()
            low = nl.lower()
            # Skip common page number patterns or lines flagged for removal
            if re.search(r'\bpage\b\s*\d+', low):
                continue
            if any(rem.lower() == low for rem in remove_lines if len(rem) > 1):
                continue
            # skip extremely short lines that are likely headers/footers
            if len(nl) <= 3:
                continue
            kept.append(nl)
        # join page lines with a space
        page_text = ' '.join(kept)
        # collapse spaces
        page_text = _multi_space.sub(' ', page_text)
        if page_text:
            cleaned_pages.append(page_text)

    # join pages with a single space (assignment asks to remove line breaks)
    cleaned = ' '.join(cleaned_pages)
    cleaned = _non_printable.sub(' ', cleaned)
    cleaned = cleaned.replace('\u2013', '-').replace('\u2014', '-')
    cleaned = _multi_space.sub(' ', cleaned).strip()
    return cleaned, list(remove_lines)


def tokenize(text: str) -> List[str]:
    # Word-level tokenizer: capture words and numbers, keep unicode letters
    if not text:
        return []
    toks = re.findall(r"\b[\w'\-]+\b", text, flags=re.UNICODE)
    toks = [t.strip("'\-").lower() for t in toks if len(t.strip("'\-")) > 0]
    return toks


def process_file(path: Path, out_root: Path, lang: str = 'eng'):
    rel = path.parent.name  # e.g. 'shariah court judgements'
    out_dir = out_root / rel
    out_dir.mkdir(parents=True, exist_ok=True)
    out_text_path = out_dir / (path.stem + '.txt')
    out_tokens_path = out_dir / (path.stem + '.tokens.json')
    out_json_path = out_dir / (path.stem + '.json')

    try:
        raw, page_texts = ocr_file(path, lang=lang)
    except Exception as e:
        print(f"[WARN] Skipping {path} due to error: {e}")
        return

    # raw is original concatenated OCR/extracted text; page_texts is per-page list
    cleaned, removed_lines = clean_pages(page_texts)
    tokens = tokenize(cleaned)

    # Write artifacts
    out_text_path.write_text(cleaned, encoding='utf-8')
    out_tokens_path.write_text(json.dumps(tokens, ensure_ascii=False, indent=2), encoding='utf-8')

    # Structured JSON as required by assignment
    meta = {
        'file_name': path.name,
        'source_folder': rel,
        'page_count': len(page_texts),
        'removed_header_footer_lines': removed_lines,
    }
    doc_json = {
        'metadata': meta,
        'raw_text': raw,
        'ocr_text': cleaned,
        'tokens': tokens,
    }
    out_json_path.write_text(json.dumps(doc_json, ensure_ascii=False, indent=2), encoding='utf-8')


def check_tesseract_available():
    if pytesseract is None:
        return False, 'pytesseract not importable'
    try:
        v = pytesseract.get_tesseract_version()
        return True, str(v)
    except Exception as e:
        return False, str(e)


def main(argv=None):
    p = argparse.ArgumentParser(description='OCR & clean judicial documents')
    p.add_argument('--inputs', '-i', nargs='+', default=['shariah court judgements', 'supreme court judgements'],
                   help='Input directories to scan')
    p.add_argument('--output', '-o', default='processed', help='Output root dir')
    p.add_argument('--lang', default='eng', help='Tesseract language code (default: eng)')
    p.add_argument('--dry-run', action='store_true', help='Only list files that would be processed')
    args = p.parse_args(argv)

    input_dirs = [Path(pth) for pth in args.inputs]
    out_root = Path(args.output)
    out_root.mkdir(parents=True, exist_ok=True)

    ok, info = check_tesseract_available()
    if not ok:
        print('[WARN] Tesseract not available: ', info)
        print('OCR will fail unless you install Tesseract and make it available on PATH.')
    else:
        print('[INFO] Found Tesseract:', info)

    files = list(find_files(input_dirs))
    if not files:
        print('[WARN] No files found in input directories. Nothing to do.')
        return

    if args.dry_run:
        print(f'Found {len(files)} files:')
        for f in files:
            print(' -', f)
        return

    for f in tqdm(files, desc='Processing files'):
        process_file(f, out_root, lang=args.lang)


if __name__ == '__main__':
    main()
