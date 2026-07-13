#!/usr/bin/env python3
"""
YY-mode parsing pipeline matching production (tokenizer-comparison.py).

For each sentence:
  1. Segment with chosen tokenizer (spacy/jieba/stanza)
  2. Run REPP (ace -Ev) on segmented text → character-aligned tokens
  3. Get spaCy POS tags (always spaCy, regardless of segmenter)
  4. Align REPP tokens to spaCy POS tags
  5. Build YY lattice string
  6. Parse with ace -yy -1 --tsdb-stdout

Reads raw (unsegmented) sentences from stdin, one per line.
Writes tsdb-format output to stdout.

Usage:
    python3 yy_pipeline.py --segmenter spacy < raw_sentences.txt > results.tsv 2>stderr.log
    python3 yy_pipeline.py --segmenter jieba --ace /path/to/ace --grammar /path/to/zhs.image < raw.txt
"""
import argparse
import re
import subprocess
import sys


def init_spacy():
    import spacy
    return spacy.load("zh_core_web_sm")


def init_stanza():
    import stanza
    return stanza.Pipeline("zh", processors="tokenize", verbose=False)


def tokenize_jieba(text, _nlp=None):
    import jieba
    return list(jieba.cut(text))


def tokenize_spacy(text, nlp):
    doc = nlp(text)
    return [token.text for token in doc]


def tokenize_stanza(text, nlp):
    doc = nlp(text)
    return [w.text for s in doc.sentences for w in s.words]


def run_repp(segmented_text, ace_binary, grammar_file, timeout=10):
    try:
        result = subprocess.run(
            [ace_binary, '-Ev', '-g', grammar_file],
            input=segmented_text + '\n',
            text=True,
            capture_output=True,
            timeout=timeout
        )
        line = result.stdout.strip()
        if not line:
            return []
        tokens = []
        for match in re.finditer(r'(\S+)<(\d+):(\d+)>', line):
            tokens.append((match.group(1), int(match.group(2)), int(match.group(3))))
        return tokens
    except (subprocess.TimeoutExpired, Exception):
        return []


def get_spacy_pos(text, nlp_spacy):
    doc = nlp_spacy(text)
    return [
        {
            'text': tok.text,
            'tag': tok.tag_,
            'idx_start': tok.idx,
            'idx_end': tok.idx + len(tok.text),
        }
        for tok in doc
    ]


def align_repp_to_spacy(repp_tokens, spacy_tokens):
    result = []
    for tok_text, cfrom, cto in repp_tokens:
        best_tag = "NN"
        best_overlap = 0
        for stok in spacy_tokens:
            overlap_start = max(cfrom, stok['idx_start'])
            overlap_end = min(cto, stok['idx_end'])
            overlap = max(0, overlap_end - overlap_start)
            if overlap > best_overlap:
                best_overlap = overlap
                best_tag = stok['tag']

        if best_overlap == 0:
            if re.match(r'^[a-zA-Z]', tok_text):
                best_tag = "FW"
            elif re.match(r'^[0-9]', tok_text):
                best_tag = "CD"
            elif re.match(r'^[。，！？；：、\u201c\u201d\u2018\u2019（）《》·]$', tok_text):
                best_tag = "PU"

        result.append({
            'text': tok_text,
            'tag': best_tag,
            'prob': 1.0,
            'cfrom': cfrom,
            'cto': cto,
        })
    return result


def build_yy_string(tagged_tokens):
    parts = []
    for i, tok in enumerate(tagged_tokens):
        text_escaped = tok['text'].replace('"', '\\"')
        yy = (
            f'({i}, {i}, {i + 1}, '
            f'<{tok["cfrom"]}:{tok["cto"]}>, 1, '
            f'"{text_escaped}", 0, "null", '
            f'"{tok["tag"]}" {tok["prob"]:.4f})'
        )
        parts.append(yy)
    return ' '.join(parts)


def preprocess_to_yy(segmented_text, nlp_spacy, ace_binary, grammar_file):
    spacy_tokens = get_spacy_pos(segmented_text, nlp_spacy)
    if not spacy_tokens:
        return ""

    repp_tokens = run_repp(segmented_text, ace_binary, grammar_file)
    if not repp_tokens:
        pos = 0
        tagged = []
        for stok in spacy_tokens:
            tagged.append({
                'text': stok['text'],
                'tag': stok['tag'],
                'prob': 1.0,
                'cfrom': pos,
                'cto': pos + len(stok['text']),
            })
            pos += len(stok['text']) + 1
        return build_yy_string(tagged)

    tagged_tokens = align_repp_to_spacy(repp_tokens, spacy_tokens)
    return build_yy_string(tagged_tokens)


def parse_yy_with_ace(yy_input, ace_binary, grammar_file, timeout=10):
    if not yy_input:
        return ""
    try:
        result = subprocess.run(
            [ace_binary, '-g', grammar_file, '-yy', '-1', '--tsdb-stdout'],
            input=yy_input,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return result.stdout.strip()
    except subprocess.TimeoutExpired:
        return ""
    except Exception:
        return ""


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--segmenter', '-s', choices=['spacy', 'jieba', 'stanza'], default='spacy')
    parser.add_argument('--ace', default=None, help='Path to ace binary')
    parser.add_argument('--grammar', default=None, help='Path to grammar .image file')
    parser.add_argument('--timeout', type=int, default=10)
    args = parser.parse_args()

    if args.ace is None:
        args.ace = '../../../ace/target/release/ace'
    if args.grammar is None:
        args.grammar = '../../../zhs.image'

    import jieba
    jieba.setLogLevel(20)

    nlp_spacy = init_spacy()

    seg_nlp = None
    if args.segmenter == 'spacy':
        tokenize = tokenize_spacy
        seg_nlp = nlp_spacy
    elif args.segmenter == 'jieba':
        tokenize = tokenize_jieba
    elif args.segmenter == 'stanza':
        seg_nlp = init_stanza()
        tokenize = tokenize_stanza

    lines = sys.stdin.read().splitlines()
    total = len(lines)

    for i, raw in enumerate(lines):
        raw = raw.strip()
        if not raw:
            continue

        segmented = ' '.join(tokenize(raw, seg_nlp))
        yy_input = preprocess_to_yy(segmented, nlp_spacy, args.ace, args.grammar)
        tsdb_line = parse_yy_with_ace(yy_input, args.ace, args.grammar, args.timeout)

        if tsdb_line:
            print(tsdb_line)
        else:
            print(f"(:readings . 0) (:error . \"pipeline-failure\")")

        if (i + 1) % 100 == 0:
            print(f"  [{i+1}/{total}]", file=sys.stderr)
            sys.stderr.flush()

    print(f"  [{total}/{total}] done", file=sys.stderr)


if __name__ == '__main__':
    main()
