# Assignment 2 — Vectors & Language Modeling (helper scripts)

This folder contains helper scripts used for Assignment 2. Below are one-line descriptions and example PowerShell commands to run the main pipeline steps.

Files and one-line descriptions
 - `step1/main.py` — Full OCR + cleaning + tokenization pipeline (use when starting from PDFs).
- `step1/preprocess.py` — Step 1: data cleaning, normalization, tokenization, stopword removal, lemmatization (use when you already have text/JSON outputs).
- `run_assignment2.py` — Simple driver that runs `main.py`, `step1/preprocess.py`, and `step1/merge_datasets.py` (runs one or all steps).
- `step1/merge_datasets.py` — Merge per-document `.json`/`.txt` outputs into a deduplicated newline-delimited JSON (`merged.jsonl`).
 - `step2/train_skipgram.py` — Train a gensim Word2Vec skip-gram model on the cleaned tokens (reads token files or merged.jsonl).
- `scripts/extract_pdf_text.py` — Utility to inspect the assignment PDF for keywords (optional).

Quick examples (PowerShell)

1) Install requirements (one-time):

```powershell
python -m pip install -r .\requirements.txt
```

2) Run preprocessing only (if you already have `.txt`/`.json` outputs):

```powershell
python .\run_assignment2.py preprocess --inputs "..\i221281_G5" "processed" --out processed\cleaned
```

3) Merge cleaned outputs into a single JSONL for modeling:

```powershell
python .\run_assignment2.py merge --inputs processed\cleaned --merge-output processed\cleaned\merged.jsonl
```

4) End-to-end (OCR -> preprocess -> merge). Use this only if you have PDFs and Tesseract installed:

```powershell
python .\run_assignment2.py all --inputs "shariah court judgements" "supreme court judgements" "..\i221281_G5" --out processed\cleaned --merge-output processed\cleaned\merged.jsonl
```

5) Train skip-gram embeddings (Step 2)

```powershell
# Train using token files folder (faster if you already have tokens):
python .\step2\train_skipgram.py --input processed\cleaned --output step2\models\skipgram.model --vector-size 100 --window 5 --min-count 2 --workers 4

# Or train using merged JSONL produced earlier:
python .\step2\train_skipgram.py --input processed\cleaned\merged.jsonl --output step2\models\skipgram.model --vector-size 100 --window 5 --min-count 2 --workers 4

# Or run from driver (will prefer merged.jsonl if available):
python .\run_assignment2.py --step2 --inputs processed\cleaned --out processed\cleaned --merge-output processed\cleaned\merged.jsonl
```

Notes
- Use `preprocess` when you already have text or JSON outputs from earlier processing (this is the minimal and fastest path for Step 1).
- The driver calls the underlying scripts with Python so the commands are reproducible on Windows PowerShell.
# Assignment 2 — OCR & Cleaning

This repository includes an OCR + cleaning pipeline for court judgement documents.

Prerequisites
- Install Tesseract OCR on Windows and add it to PATH:
  - Download from https://github.com/tesseract-ocr/tesseract/releases and run the installer.
  - After installation, ensure `tesseract.exe` is on your PATH (restart terminal/VS Code if needed).
- Install Poppler (required by `pdf2image` to convert PDFs to images):
  - Download a Windows binary (e.g., from `https://github.com/oschwartz10612/poppler-windows/releases`) and add the `bin/` folder to PATH.

Install Python dependencies

```powershell
pip install -r requirements.txt
```

Usage

```powershell
# if starting from PDFs/images: run the OCR pipeline under step1/
python .\step1\main.py --inputs "shariah court judgements" "supreme court judgements" --output processed
```

This will create a `processed/` directory with `.txt` (cleaned text) and `.tokens.json` (token lists) files mirroring each input folder.

If you just want to see which files would be processed:

```powershell
python .\step1\main.py --dry-run
```

Notes
- The cleaning in `main.py` is intentionally conservative; adjust `clean_text` and `tokenize` to suit downstream tasks (e.g., lowercasing, stopword removal, sentence splitting).
- If Tesseract or poppler are missing, the script will warn and skip files it cannot process. Install them to enable full functionality.
