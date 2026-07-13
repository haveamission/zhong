#!/usr/bin/env python3
"""Segment raw Chinese text using spaCy, jieba, or stanza.

Usage:
    python3 segment.py [--segmenter spacy|jieba|stanza] < raw.txt > segmented.txt

Reads one sentence per line from stdin, writes space-separated tokens to stdout.
Default segmenter: spacy
"""
import argparse
import sys


def segment_spacy(lines):
    import spacy
    nlp = spacy.load("zh_core_web_sm")
    nlp.max_length = 2_000_000
    for line in lines:
        line = line.strip()
        if not line:
            yield ""
            continue
        doc = nlp(line)
        yield " ".join(token.text for token in doc)


def segment_jieba(lines):
    import jieba
    jieba.setLogLevel(20)
    for line in lines:
        line = line.strip()
        if not line:
            yield ""
            continue
        yield " ".join(jieba.cut(line))


def segment_stanza(lines):
    import stanza
    nlp = stanza.Pipeline("zh", processors="tokenize", verbose=False)
    for line in lines:
        line = line.strip()
        if not line:
            yield ""
            continue
        doc = nlp(line)
        yield " ".join(w.text for s in doc.sentences for w in s.words)


SEGMENTERS = {
    "spacy": segment_spacy,
    "jieba": segment_jieba,
    "stanza": segment_stanza,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--segmenter", "-s",
        choices=SEGMENTERS.keys(),
        default="spacy",
    )
    args = parser.parse_args()

    lines = [line for line in sys.stdin]
    for segmented in SEGMENTERS[args.segmenter](lines):
        print(segmented)


if __name__ == "__main__":
    main()
