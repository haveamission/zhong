#!/usr/bin/env python3.11
"""
Generate YY strings for aspect test sentences and parse against two grammar images.
"""
import re
import subprocess
import sys

ACE = "/Users/andy/Desktop/Projects/GrammarRuleGen/ace/target/release/ace"
GRAMMAR_ANY = "/Users/andy/Desktop/Projects/GrammarRuleGen/zhs.image"  # for REPP only
BASELINE = "/tmp/zhs_e7d6715.image"
ASPECT = "/tmp/zhs_aspect_closed_noloc.image"

SPLIT_PUNCT = set('。！？；，.!?;')

SENTENCES = [
    "他 慢慢 正在 认真 工作",
    "她 已经 认真 完成 了 作业",
    "我 正在 慢慢 学习 中文",
    "学生 们 正在 认真 听 老师 讲课",
    "他 正在 重新 审查 报告",
]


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


def get_yy_strings(sentence, nlp):
    chunks = split_sentence(sentence)
    print(f"  Chunks: {chunks}", file=sys.stderr)

    all_pos = []
    for chunk in chunks:
        doc = nlp(chunk)
        all_pos.append([
            {'text': t.text, 'tag': t.tag_, 'idx_start': t.idx, 'idx_end': t.idx + len(t.text)}
            for t in doc
        ])

    # Run REPP
    input_text = '\n'.join(chunks) + '\n'
    result = subprocess.run(
        [ACE, '-Ev', '-g', GRAMMAR_ANY],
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

    print(f"  REPP: {len(all_repp)} results for {len(chunks)} chunks", file=sys.stderr)
    while len(all_repp) < len(chunks):
        all_repp.append([])

    yy_strings = []
    for i, chunk in enumerate(chunks):
        if all_repp[i]:
            tagged = align(all_repp[i], all_pos[i])
            yy = build_yy(tagged)
        elif all_pos[i]:
            yy = fallback_yy(all_pos[i])
        else:
            yy = ""
        yy_strings.append(yy)
    return yy_strings


def parse_with_grammar(yy_strings, grammar_path):
    """Parse a list of YY strings with ACE, return list of (readings, pedges)."""
    input_text = '\n'.join(yy_strings) + '\n'
    result = subprocess.run(
        [ACE, '-yy', '-n', '100', '--timeout', '60', '-R', '--tsdb-stdout', '-g', grammar_path],
        input=input_text, text=True, capture_output=True, timeout=300
    )

    results = []
    for line in result.stdout.split('\n'):
        line = line.strip()
        if not line:
            continue
        readings_m = re.search(r'\(:readings \. (\d+)\)', line)
        pedges_m = re.search(r'\(:pedges \. (\d+)\)', line)
        if readings_m or pedges_m:
            readings = int(readings_m.group(1)) if readings_m else 0
            pedges = int(pedges_m.group(1)) if pedges_m else 0
            results.append((readings, pedges))
    return results


def main():
    import spacy
    print("Loading spaCy zh_core_web_trf...", file=sys.stderr)
    nlp = spacy.load("zh_core_web_trf")
    nlp.max_length = 2_000_000

    all_sentence_yy = []  # list of (sentence_idx, chunk_idx, yy_string)
    sentence_chunk_map = []  # for each sentence, list of chunk indices into flat list

    flat_yy = []
    flat_idx = 0

    print("\n=== Generating YY strings ===", file=sys.stderr)
    for si, sentence in enumerate(SENTENCES):
        print(f"\nSentence {si+1}: {sentence}", file=sys.stderr)
        yy_strings = get_yy_strings(sentence, nlp)

        chunk_indices = []
        for yy in yy_strings:
            flat_yy.append(yy)
            chunk_indices.append(flat_idx)
            flat_idx += 1
        sentence_chunk_map.append(chunk_indices)

        # Save to files
        outpath = f"/tmp/aspect_test_{si+1}.txt"
        with open(outpath, 'w') as f:
            for yy in yy_strings:
                f.write(yy + '\n')
        print(f"  Saved to {outpath}", file=sys.stderr)
        for j, yy in enumerate(yy_strings):
            print(f"  YY[{j}] (len={len(yy)}): {yy[:120]}...", file=sys.stderr)

    print(f"\nTotal YY strings to parse: {len(flat_yy)}", file=sys.stderr)

    print("\n=== Parsing with BASELINE image ===", file=sys.stderr)
    baseline_results = parse_with_grammar(flat_yy, BASELINE)
    print(f"  Got {len(baseline_results)} results", file=sys.stderr)

    print("\n=== Parsing with ASPECT-FIXED image ===", file=sys.stderr)
    aspect_results = parse_with_grammar(flat_yy, ASPECT)
    print(f"  Got {len(aspect_results)} results", file=sys.stderr)

    # Pad results if needed
    while len(baseline_results) < len(flat_yy):
        baseline_results.append((0, 0))
    while len(aspect_results) < len(flat_yy):
        aspect_results.append((0, 0))

    print("\n" + "="*70)
    print("RESULTS: readings / pedges")
    print("="*70)
    print(f"{'Sentence':<6} {'Chunk':<6} {'Baseline Readings':<20} {'Baseline Pedges':<18} {'Aspect Readings':<18} {'Aspect Pedges':<15} {'Delta'}")
    print("-"*70)

    for si, sentence in enumerate(SENTENCES):
        chunk_indices = sentence_chunk_map[si]
        for j, ci in enumerate(chunk_indices):
            br, bp = baseline_results[ci] if ci < len(baseline_results) else (0, 0)
            ar, ap = aspect_results[ci] if ci < len(aspect_results) else (0, 0)
            delta = ar - br
            delta_str = f"+{delta}" if delta > 0 else str(delta)
            label = f"S{si+1}" if j == 0 else ""
            print(f"{label:<6} {j:<6} {br:<20} {bp:<18} {ar:<18} {ap:<15} {delta_str}")
        if len(chunk_indices) > 0:
            print(f"       Sentence: {sentence}")
            print()


if __name__ == '__main__':
    main()
