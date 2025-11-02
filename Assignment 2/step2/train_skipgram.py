#!/usr/bin/env python3
"""
Train a skip-gram Word2Vec model (Gensim) on the cleaned tokens produced in Step 1.

Usage:
  python step2/train_skipgram.py --input processed/cleaned --output models/skipgram.model --size 100 --window 5 --min-count 2

This script accepts either a folder of token JSON files (*.tokens.json) or a merged JSONL with 'tokens' arrays.
"""

from pathlib import Path
import argparse
import json
import logging
from typing import Iterable, List, Optional

from gensim.models import Word2Vec

logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')


class TokenCorpus:
    """Iterable corpus that yields token lists from a folder or merged JSONL file.

    This avoids loading everything into memory and works as a gensim corpus.
    """

    def __init__(self, path: Path):
        self.path = path

    def __iter__(self):
        if self.path.is_file():
            # assume merged JSONL
            with self.path.open('r', encoding='utf-8') as fh:
                for line in fh:
                    try:
                        obj = json.loads(line)
                        toks = obj.get('tokens')
                        if isinstance(toks, list) and toks:
                            yield toks
                    except Exception:
                        continue
        else:
            for p in sorted(self.path.rglob('*.tokens.json')):
                try:
                    toks = json.loads(p.read_text(encoding='utf-8'))
                    if isinstance(toks, list) and toks:
                        yield toks
                except Exception:
                    continue


def probe_model(model: Word2Vec, probes: Optional[List[str]] = None, topn: int = 10):
    probes = probes or []
    out = {}
    for w in probes:
        if w in model.wv:
            neigh = model.wv.most_similar(w, topn=topn)
            out[w] = neigh
            logging.info('Top %d neighbors for %s: %s', topn, w, neigh)
        else:
            logging.warning('Probe word not in vocabulary: %s', w)
    return out


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--input', '-i', required=True, help='Input folder (processed/cleaned) or merged.jsonl file')
    p.add_argument('--output', '-o', default='models/skipgram.model', help='Output path to save the gensim model')
    p.add_argument('--vector-size', type=int, default=100, help='Embedding vector size')
    p.add_argument('--window', type=int, default=5, help='Context window')
    p.add_argument('--min-count', type=int, default=2, help='Minimum token frequency')
    p.add_argument('--workers', type=int, default=1, help='Worker threads')
    p.add_argument('--epochs', type=int, default=5, help='Number of training epochs')
    p.add_argument('--probe', nargs='*', help='Words to probe nearest neighbors for after training')
    args = p.parse_args(argv)

    inp = Path(args.input)
    if not inp.exists():
        logging.error('Input path not found: %s', inp)
        return

    corpus = TokenCorpus(inp)

    # Build vocab & train in streaming mode
    logging.info('Building vocabulary from corpus: %s', inp)
    model = Word2Vec(vector_size=args.vector_size, window=args.window, min_count=args.min_count,
                     sg=1, workers=args.workers)
    model.build_vocab(corpus_iterable=corpus)
    logging.info('Vocabulary size: %d', len(model.wv))

    logging.info('Training model for %d epochs...', args.epochs)
    model.train(corpus_iterable=corpus, total_examples=model.corpus_count, epochs=args.epochs)

    outp = Path(args.output)
    outp.parent.mkdir(parents=True, exist_ok=True)
    model.save(str(outp))
    logging.info('Saved model to %s', outp)

    txt_vec = outp.with_suffix('.vec.txt')
    model.wv.save_word2vec_format(str(txt_vec), binary=False)
    logging.info('Saved word vectors to %s', txt_vec)

    if args.probe:
        probe_model(model, probes=args.probe)


if __name__ == '__main__':
    main()
