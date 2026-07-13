#!/usr/bin/env python3.11
"""
Extract YY lattice strings for a single input sentence.
Reads one line from stdin (space-separated tokens), splits on punctuation,
runs spaCy POS tagging + REPP, builds YY strings, prints one per line.
"""
import argparse
import re
import subprocess
import sys

SPLIT_PUNCT = set('。！？；，.!?;')


def split_sentence(segmented_line):
    tokens = segmented_line.split()
    chunks = []
    current = []
    for tok in tokens:
        current.append(tok)
        if tok in SPLIT_PUNCT:
            chunks.append(' '.join(current))
            current = []
    if current:
        chunks.append(' '.join(current))
    return [c for c in chunks if c.strip()]


def align(repp_tokens, spacy_tokens):
    result = []
    for tok_text, cfrom, cto in repp_tokens:
        best_tag, best_overlap = "NN", 0
        for stok in spacy_tokens:
            ov = max(0, min(cto, stok['idx_end']) - max(cfrom, stok['idx_start']))
            if ov > best_overlap:
                best_overlap = ov
                best_tag = stok['tag']
        if best_overlap == 0:
            if re.match(r'^[a-zA-Z]', tok_text): best_tag = "FW"
            elif re.match(r'^[0-9]', tok_text): best_tag = "CD"
            elif re.match(r'^[。，！？；：、\u201c\u201d\u2018\u2019（）《》·]$', tok_text): best_tag = "PU"
        result.append({'text': tok_text, 'tag': best_tag, 'prob': 1.0, 'cfrom': cfrom, 'cto': cto})
    return result


def build_yy(tagged):
    parts = []
    for i, t in enumerate(tagged):
        esc = t['text'].replace('"', '\\"')
        parts.append(f'({i}, {i}, {i+1}, <{t["cfrom"]}:{t["cto"]}>, 1, "{esc}", 0, "null", "{t["tag"]}" {t["prob"]:.4f})')
    return ' '.join(parts)


def fallback_yy(spacy_tokens):
    tagged = []
    pos = 0
    for s in spacy_tokens:
        tagged.append({'text': s['text'], 'tag': s['tag'], 'prob': 1.0, 'cfrom': pos, 'cto': pos + len(s['text'])})
        pos += len(s['text']) + 1
    return build_yy(tagged)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ace', required=True)
    parser.add_argument('--grammar', required=True)
    args = parser.parse_args()

    line = sys.stdin.readline().strip()
    if not line:
        print("ERROR: no input", file=sys.stderr)
        sys.exit(1)

    chunks = split_sentence(line)
    print(f"Input sentence: {line}", file=sys.stderr)
    print(f"Chunks ({len(chunks)}): {chunks}", file=sys.stderr)

    import spacy
    nlp = spacy.load("zh_core_web_trf")
    nlp.max_length = 2_000_000

    all_pos = []
    for chunk in chunks:
        doc = nlp(chunk)
        all_pos.append([
            {'text': t.text, 'tag': t.tag_, 'idx_start': t.idx, 'idx_end': t.idx + len(t.text)}
            for t in doc
        ])

    # Run REPP batch on all chunks
    input_text = '\n'.join(chunks) + '\n'
    result = subprocess.run(
        [args.ace, '-Ev', '-g', args.grammar],
        input=input_text, text=True, capture_output=True, timeout=60
    )

    all_repp = []
    for rline in result.stdout.split('\n'):
        rline = rline.strip()
        if not rline:
            continue
        tokens = []
        for m in re.finditer(r'(\S+)<(\d+):(\d+)>', rline):
            tokens.append((m.group(1), int(m.group(2)), int(m.group(3))))
        if tokens:
            all_repp.append(tokens)

    print(f"REPP results: {len(all_repp)} for {len(chunks)} chunks", file=sys.stderr)
    while len(all_repp) < len(chunks):
        all_repp.append([])

    for i, chunk in enumerate(chunks):
        print(f"\nChunk {i}: {chunk}", file=sys.stderr)
        if all_repp[i]:
            print(f"  REPP tokens: {all_repp[i]}", file=sys.stderr)
            tagged = align(all_repp[i], all_pos[i])
            yy = build_yy(tagged)
        elif all_pos[i]:
            print(f"  Using fallback (no REPP output)", file=sys.stderr)
            yy = fallback_yy(all_pos[i])
        else:
            yy = ""
        print(yy)


if __name__ == '__main__':
    main()
