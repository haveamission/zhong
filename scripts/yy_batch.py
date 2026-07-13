#!/usr/bin/env python3
"""
Batch YY-mode parsing pipeline matching production behavior.

Steps:
  1. Segment all sentences with chosen tokenizer
  2. Get spaCy POS tags for all segmented sentences (always spaCy)
  3. Run REPP batch (ace -Ev) on all segmented sentences
  4. Align REPP tokens to spaCy POS, build YY lattice strings
  5. Parse all YY strings in batch (ace -yy -1 --tsdb-stdout)

Reads raw (unsegmented) sentences from stdin, one per line.
Writes tsdb-format results to stdout.

Usage:
    python3 yy_batch.py --segmenter spacy --ace ./ace --grammar ./zhs.image < raw.txt > results.tsv
"""
import argparse
import re
import subprocess
import sys


def segment_all(lines, segmenter):
    if segmenter == 'spacy':
        import spacy
        nlp = spacy.load("zh_core_web_sm")
        nlp.max_length = 2_000_000
        results = []
        for line in lines:
            doc = nlp(line)
            results.append(' '.join(t.text for t in doc))
        return results
    elif segmenter == 'jieba':
        import jieba
        jieba.setLogLevel(20)
        return [' '.join(jieba.cut(line)) for line in lines]
    elif segmenter == 'stanza':
        import stanza
        nlp = stanza.Pipeline("zh", processors="tokenize", verbose=False)
        results = []
        for line in lines:
            doc = nlp(line)
            results.append(' '.join(w.text for s in doc.sentences for w in s.words))
        return results


def get_all_spacy_pos(segmented_lines):
    import spacy
    nlp = spacy.load("zh_core_web_sm")
    nlp.max_length = 2_000_000
    all_pos = []
    for line in segmented_lines:
        doc = nlp(line)
        all_pos.append([
            {'text': t.text, 'tag': t.tag_, 'idx_start': t.idx, 'idx_end': t.idx + len(t.text)}
            for t in doc
        ])
    return all_pos


def run_repp_batch(segmented_lines, ace_binary, grammar_file):
    input_text = '\n'.join(segmented_lines) + '\n'
    result = subprocess.run(
        [ace_binary, '-Ev', '-g', grammar_file],
        input=input_text,
        text=True,
        capture_output=True,
        timeout=600
    )

    repp_lines = result.stdout.split('\n')
    all_tokens = []
    for rline in repp_lines:
        rline = rline.strip()
        if not rline:
            continue
        tokens = []
        for match in re.finditer(r'(\S+)<(\d+):(\d+)>', rline):
            tokens.append((match.group(1), int(match.group(2)), int(match.group(3))))
        if tokens:
            all_tokens.append(tokens)

    return all_tokens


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


def fallback_yy(spacy_tokens):
    tagged = []
    pos = 0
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


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--segmenter', '-s', choices=['spacy', 'jieba', 'stanza'], default='spacy')
    parser.add_argument('--ace', required=True, help='Path to ace binary')
    parser.add_argument('--grammar', required=True, help='Path to grammar .image file')
    args = parser.parse_args()

    raw_lines = [l.strip() for l in sys.stdin if l.strip()]
    total = len(raw_lines)
    print(f"Segmenting {total} sentences with {args.segmenter}...", file=sys.stderr)

    segmented = segment_all(raw_lines, args.segmenter)
    print(f"Getting spaCy POS tags...", file=sys.stderr)

    all_pos = get_all_spacy_pos(segmented)
    print(f"Running REPP batch...", file=sys.stderr)

    all_repp = run_repp_batch(segmented, args.ace, args.grammar)
    print(f"Got {len(all_repp)} REPP results for {total} sentences", file=sys.stderr)

    # Pad if REPP returned fewer results (some sentences may produce no output)
    while len(all_repp) < total:
        all_repp.append([])

    print(f"Building YY strings...", file=sys.stderr)
    yy_lines = []
    for i in range(total):
        if all_repp[i]:
            tagged = align_repp_to_spacy(all_repp[i], all_pos[i])
            yy_lines.append(build_yy_string(tagged))
        elif all_pos[i]:
            yy_lines.append(fallback_yy(all_pos[i]))
        else:
            yy_lines.append("")

    non_empty = sum(1 for y in yy_lines if y)
    print(f"Parsing {non_empty} YY strings with ACE...", file=sys.stderr)

    yy_input = '\n'.join(yy_lines) + '\n'
    result = subprocess.run(
        [args.ace, '-g', args.grammar, '-yy', '-1', '--tsdb-stdout', '--timeout', '30'],
        input=yy_input,
        text=True,
        capture_output=True,
        timeout=7200
    )

    sys.stdout.write(result.stdout)
    print(f"Done.", file=sys.stderr)


if __name__ == '__main__':
    main()
