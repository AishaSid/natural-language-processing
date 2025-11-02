"""Merge per-document JSON/text outputs from multiple folders into one deduplicated JSONL dataset.

Usage:
    python scripts/merge_datasets.py --inputs "processed" "../Assignment1/outputs" --output merged.jsonl

Behavior:
- Looks for per-document `.json` files (preferred). If absent, tries to use `.txt` + `.tokens.json`.
- Normalizes into a single record structure with fields:
    - id: sha256(raw_text)
    - file_name
    - source_folder
    - raw_text
    - ocr_text
    - tokens
    - metadata (copied if present)
- Deduplicates by sha256(raw_text).
- Writes newline-delimited JSON (JSONL).
"""
from pathlib import Path
import argparse
import json
import hashlib
from typing import Optional


def sha256_text(s: str) -> str:
    h = hashlib.sha256()
    h.update(s.encode('utf-8'))
    return h.hexdigest()


def load_record_from_json(path: Path) -> Optional[dict]:
    try:
        j = json.loads(path.read_text(encoding='utf-8'))
    except Exception:
        return None
    # try to map to expected fields
    rec = {}
    rec['file_name'] = path.name
    # metadata may contain source_folder/page_count etc.
    meta = j.get('metadata') if isinstance(j, dict) else None
    rec['metadata'] = meta or {}
    rec['raw_text'] = j.get('raw_text') or j.get('input') or j.get('ocr_text') or ''
    rec['ocr_text'] = j.get('ocr_text') or rec['raw_text']
    rec['tokens'] = j.get('tokens') or []
    return rec


def load_record_from_txt(path: Path) -> dict:
    txt = path.read_text(encoding='utf-8')
    tokens_path = path.with_suffix(path.suffix + '.tokens.json')
    tokens = []
    if tokens_path.exists():
        try:
            tokens = json.loads(tokens_path.read_text(encoding='utf-8'))
        except Exception:
            tokens = []
    rec = {
        'file_name': path.name,
        'metadata': {},
        'raw_text': txt,
        'ocr_text': txt,
        'tokens': tokens,
    }
    return rec


def find_docs(input_dirs):
    docs = []
    for d in input_dirs:
        p = Path(d)
        if not p.exists():
            continue
        # prefer .json files
        for j in p.rglob('*.json'):
            # skip aggregated merged file names
            if j.name == 'merged.jsonl':
                continue
            docs.append(j)
        # also allow .txt files (without corresponding .json)
        for t in p.rglob('*.txt'):
            # skip files that have a .json counterpart we've already added
            j = t.with_suffix('.json')
            if j.exists():
                continue
            docs.append(t)
    return docs


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--inputs', '-i', nargs='+', required=True, help='Input folders to scan')
    p.add_argument('--output', '-o', default='merged.jsonl', help='Output JSONL file')
    args = p.parse_args(argv)

    inputs = args.inputs
    docs = find_docs(inputs)
    print(f'Found {len(docs)} document files')

    seen = set()
    out_path = Path(args.output)
    with out_path.open('w', encoding='utf-8') as ofh:
        for doc in docs:
            if doc.suffix.lower() == '.json':
                rec = load_record_from_json(doc)
            else:
                rec = load_record_from_txt(doc)
            if rec is None:
                continue
            raw = rec.get('raw_text') or ''
            if not raw.strip():
                continue
            idv = sha256_text(raw)
            if idv in seen:
                continue
            seen.add(idv)
            rec['id'] = idv
            # add source_folder if absent
            if not rec.get('metadata'):
                rec['metadata'] = {}
            if 'source_folder' not in rec['metadata']:
                rec['metadata']['source_folder'] = str(doc.parent)
            ofh.write(json.dumps(rec, ensure_ascii=False) + '\n')

    print('Wrote', out_path)


if __name__ == '__main__':
    main()
