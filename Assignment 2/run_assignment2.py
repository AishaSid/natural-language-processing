#!/usr/bin/env python3
"""
Simple driver for Assignment 2 (Vectors & Language Modeling).

Provides a tiny wrapper to run the three main steps used for Assignment 2:
 - ocr: run `main.py` (OCR + cleaning when starting from PDFs)
 - preprocess: run `preprocess.py` (clean + tokenize existing text/json)
 - merge: run `scripts/merge_datasets.py` (merge per-doc outputs into JSONL)

This wrapper calls the scripts with Python so running is one command.
"""

import argparse
import subprocess
import sys
from pathlib import Path


def run_command(cmd: list):
    print('[RUN]',' '.join(cmd))
    res = subprocess.run(cmd)
    if res.returncode != 0:
        raise SystemExit(res.returncode)


def main(argv=None):
    p = argparse.ArgumentParser(description='Driver for Assignment 2 pipeline')
    p.add_argument('action', choices=['ocr', 'preprocess', 'merge', 'all'],
                   help='Action to run')
    p.add_argument('--inputs', '-i', nargs='+', default=['processed', '../i221281_G5'],
                   help='Input folders/files (passed to scripts)')
    p.add_argument('--out', '-o', default='processed/cleaned', help='Output folder for cleaned files or merged dataset')
    p.add_argument('--merge-output', default='processed/cleaned/merged.jsonl', help='Path to merged JSONL output')
    p.add_argument('--lang', default='eng', help='Language code for OCR (if running OCR)')
    p.add_argument('--merge', action='store_true', help='Pass --merge to preprocess to create merged.jsonl in preprocess step')
    p.add_argument('--step2', action='store_true', help='Run Step 2 (train skip-gram) after preprocessing/merge')
    args, unknown = p.parse_known_args(argv)

    py = sys.executable
    base = Path(__file__).parent

    if args.action in ('ocr', 'all'):
        # call main.py OCR pipeline (now canonical under step1/)
        cmd = [py, str(base / 'step1' / 'main.py'), '--output', 'processed', '--lang', args.lang]
        # allow passing custom inputs
        if args.inputs:
            cmd += ['--inputs'] + args.inputs
        run_command(cmd)

    if args.action in ('preprocess', 'all'):
        # call preprocess.py to clean/tokenize existing text/json files
        cmd = [py, str(base / 'step1' / 'preprocess.py'), '--out', args.out]
        if args.inputs:
            cmd += ['--inputs'] + args.inputs
        if args.merge:
            cmd += ['--merge']
        # preserve unknown args if user passed extra options
        if unknown:
            cmd += unknown
        run_command(cmd)

    if args.action in ('merge', 'all'):
        # call merge_datasets.py to create a merged JSONL dataset (now under step1/)
        merge_script = base / 'step1' / 'merge_datasets.py'
        cmd = [py, str(merge_script), '--inputs'] + args.inputs + ['--output', args.merge_output]
        run_command(cmd)

    if args.step2 or args.action == 'all':
        # run step2 training using default paths unless user supplied a different input
        step2_script = base / 'step2' / 'train_skipgram.py'
        # use merged.jsonl if present under out, else use out folder for token files
        preferred = Path(args.merge_output)
        if preferred.exists():
            step2_input = str(preferred)
        else:
            step2_input = args.out
        cmd = [py, str(step2_script), '--input', step2_input, '--output', str(Path('step2') / 'models' / 'skipgram.model'), '--vector-size', '100', '--window', '5', '--min-count', '2']
        run_command(cmd)


if __name__ == '__main__':
    main()
