#!/usr/bin/env python3.11
"""
Get derivation trees for sentences using the same pipeline as yy_batch2.py.
Outputs derivation trees (not tsdb) for each chunk.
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
    parser.add_argument('--baseline', help='Baseline grammar image for comparison')
    args = parser.parse_args()

    line = sys.stdin.readline().strip()
    if not line:
        print("ERROR: no input", file=sys.stderr)
        sys.exit(1)

    chunks = split_sentence(line)
    print(f"Sentence: {line}")
    print(f"Chunks ({len(chunks)}): {chunks}")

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

    # Run REPP batch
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

    while len(all_repp) < len(chunks):
        all_repp.append([])

    # Build YY strings
    yy_lines = []
    for i in range(len(chunks)):
        if all_repp[i]:
            tagged = align(all_repp[i], all_pos[i])
            yy_lines.append(build_yy(tagged))
        elif all_pos[i]:
            yy_lines.append(fallback_yy(all_pos[i]))
        else:
            yy_lines.append("")

    # Parse each chunk individually with derivation output
    for i, (chunk, yy) in enumerate(zip(chunks, yy_lines)):
        if not yy:
            print(f"\n--- Chunk {i}: {chunk} ---")
            print("  (empty YY)")
            continue

        print(f"\n--- Chunk {i}: {chunk} ---")
        print(f"YY: {yy}")

        # Feature image - derivation output (no --tsdb-stdout)
        proc = subprocess.run(
            [args.ace, '-g', args.grammar, '-yy', '-1', '--timeout', '30'],
            input=yy + '\n', text=True, capture_output=True, timeout=60
        )
        print(f"\nFEATURE DERIVATION:")
        print(proc.stdout)
        if proc.stderr.strip():
            # Extract just the readings count from stderr
            for sl in proc.stderr.strip().split('\n'):
                if 'readings' in sl or 'NOTE' in sl:
                    print(f"  [{sl.strip()}]")

        # Baseline image
        if args.baseline:
            proc2 = subprocess.run(
                [args.ace, '-g', args.baseline, '-yy', '-1', '--tsdb-stdout', '--timeout', '30'],
                input=yy + '\n', text=True, capture_output=True, timeout=60
            )
            rm = re.search(r'\(:readings \. (\d+)\)', proc2.stdout)
            readings = rm.group(1) if rm else "?"
            print(f"BASELINE: readings={readings}")


if __name__ == '__main__':
    main()
