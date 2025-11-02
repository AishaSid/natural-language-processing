#!/usr/bin/env python3
"""
Preprocessing pipeline for Assignment 2 (step 1).

Usage: run from the `Assignment 2/` folder or pass paths via --inputs.

What it does:
 - Loads documents from JSON files (e.g. in `../i221281_G5/`) and text files in
   the `processed/` directory.
 - Normalizes unicode, removes non-printable characters, collapses whitespace.
 - Tokenizes with NLTK, removes stopwords, lemmatizes tokens.
 - Writes cleaned text and token lists to `processed/cleaned/` and creates a
   merged JSONL dataset `processed/cleaned/merged.jsonl` for downstream use.

This script downloads NLTK resources on first run if needed.
"""

from pathlib import Path
import json
import re
import unicodedata
import argparse
import logging
from typing import List, Iterable

import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import TreebankWordTokenizer

logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')


def ensure_nltk_resources():
    # Map resource names to nltk.data paths
    resources = {
        'punkt': 'tokenizers/punkt',
        'wordnet': 'corpora/wordnet',
        'omw-1.4': 'corpora/omw-1.4',
        'stopwords': 'corpora/stopwords',
    }
    for name, path in resources.items():
        try:
            nltk.data.find(path)
        except LookupError:
            logging.info(f"Downloading NLTK resource: {name}")
            nltk.download(name)


_non_printable = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_multi_space = re.compile(r"\s{2,}")
_bracket_ref = re.compile(r"\[\d+\]|\d+")


def normalize_text(text: str) -> str:
    if not text:
        return ""
    # Unicode normalization
    text = unicodedata.normalize('NFKC', text)
    # remove non-printable
    text = _non_printable.sub(' ', text)
    # remove common bracketed references [1], [12]
    text = re.sub(r"\[\s*\d+\s*\]", ' ', text)
    # replace various dash characters with simple hyphen
    text = text.replace('\u2013', '-').replace('\u2014', '-')
    # collapse whitespace
    text = _multi_space.sub(' ', text)
    return text.strip()


def extract_text_from_json(data) -> List[str]:
    """Extract text fields heuristically from JSON objects or arrays."""
    texts = []
    if isinstance(data, dict):
        # common keys
        for key in ('ocr_text', 'ocr', 'raw_text', 'text', 'content', 'full_text'):
            if key in data and isinstance(data[key], str):
                texts.append(data[key])
        # sometimes tokens are stored as list -> join
        if not texts:
            # try to find any string value
            for v in data.values():
                if isinstance(v, str) and len(v) > 50:
                    texts.append(v)
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, str):
                texts.append(item)
            elif isinstance(item, dict):
                texts.extend(extract_text_from_json(item))
    return texts


def tokenize_and_lemmatize(text: str, stopset: set, lemmatizer: WordNetLemmatizer) -> List[str]:
    # Use Treebank tokenizer to avoid requiring the punkt resource variant
    tokenizer = TreebankWordTokenizer()
    toks = tokenizer.tokenize(text)
    cleaned = []
    for t in toks:
        t = t.lower()
        # keep words and numbers (drop punctuation-only tokens)
        if re.fullmatch(r"\W+", t):
            continue
        # strip leading/trailing punctuation
        t = t.strip("'\"()[]{}.,:;!?-—")
        if not t:
            continue
        if t in stopset:
            continue
        lemma = lemmatizer.lemmatize(t)
        cleaned.append(lemma)
    return cleaned


def process_txt_file(path: Path, out_dir: Path, stopset: set, lemmatizer: WordNetLemmatizer):
    text = path.read_text(encoding='utf-8', errors='ignore')
    text = normalize_text(text)
    tokens = tokenize_and_lemmatize(text, stopset, lemmatizer)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_text = out_dir / (path.stem + '.clean.txt')
    out_tokens = out_dir / (path.stem + '.tokens.json')
    out_text.write_text(text, encoding='utf-8')
    out_tokens.write_text(json.dumps(tokens, ensure_ascii=False, indent=2), encoding='utf-8')
    return {'source': str(path), 'clean_text': str(out_text), 'tokens_file': str(out_tokens), 'tokens': tokens}


def process_json_file(path: Path, out_dir: Path, stopset: set, lemmatizer: WordNetLemmatizer):
    raw = path.read_text(encoding='utf-8', errors='ignore')
    try:
        obj = json.loads(raw)
    except Exception:
        # if not valid json, treat as plain text
        return process_txt_file(path, out_dir, stopset, lemmatizer)

    texts = extract_text_from_json(obj)
    if not texts:
        # fallback: stringify the JSON and clean
        texts = [json.dumps(obj, ensure_ascii=False)]

    combined = ' \n '.join([normalize_text(t) for t in texts if t])
    tokens = tokenize_and_lemmatize(combined, stopset, lemmatizer)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_text = out_dir / (path.stem + '.clean.txt')
    out_tokens = out_dir / (path.stem + '.tokens.json')
    out_meta = out_dir / (path.stem + '.meta.json')

    out_text.write_text(combined, encoding='utf-8')
    out_tokens.write_text(json.dumps(tokens, ensure_ascii=False, indent=2), encoding='utf-8')
    meta = {'source': str(path), 'extracted_text_fields': len(texts)}
    out_meta.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    return {'source': str(path), 'clean_text': str(out_text), 'tokens_file': str(out_tokens), 'tokens': tokens}


def discover_input_files(inputs: Iterable[Path]):
    for p in inputs:
        if not p.exists():
            continue
        if p.is_dir():
            for f in p.rglob('*'):
                if f.suffix.lower() in ('.txt', '.json'):
                    yield f
        else:
            if p.suffix.lower() in ('.txt', '.json'):
                yield p


def main(argv=None):
    ensure_nltk_resources()
    stopset = set(stopwords.words('english'))
    lemmatizer = WordNetLemmatizer()

    p = argparse.ArgumentParser(description='Preprocess judicial documents (clean + tokenize + lemmatize)')
    p.add_argument('--inputs', '-i', nargs='+', default=['processed', '../i221281_G5'],
                   help='Input folders to scan (defaults: processed and ../i221281_G5)')
    p.add_argument('--out', '-o', default='processed/cleaned', help='Output folder for cleaned files')
    p.add_argument('--merge', action='store_true', help='Create merged JSONL at {out}/merged.jsonl')
    args = p.parse_args(argv)

    inputs = [Path(pth) for pth in args.inputs]
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for f in discover_input_files(inputs):
        try:
            if f.suffix.lower() == '.txt':
                res = process_txt_file(f, out_dir, stopset, lemmatizer)
            else:
                res = process_json_file(f, out_dir, stopset, lemmatizer)
            results.append(res)
            logging.info(f"Processed {f} -> {res['clean_text']}")
        except Exception as e:
            logging.warning(f"Failed to process {f}: {e}")

    if args.merge:
        merged_path = out_dir / 'merged.jsonl'
        with merged_path.open('w', encoding='utf-8') as mh:
            for r in results:
                mh.write(json.dumps({'source': r['source'], 'tokens': r['tokens']}, ensure_ascii=False))
                mh.write('\n')
        logging.info(f'Wrote merged dataset: {merged_path}')

    logging.info('Preprocessing completed. Cleaned files are under: %s' % out_dir)


if __name__ == '__main__':
    main()
