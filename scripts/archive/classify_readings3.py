#!/usr/bin/env python3.11
"""
Classify readings for 14 sentences by presence of rbst-np-place-adp / mod-head-int-aspect.
Uses --tsdb-stdout to get derivations since ACE only outputs derivations to a TTY otherwise.
"""
import subprocess
import sys
import re

PROJECT = "/Users/andy/Desktop/Projects/GrammarRuleGen"
ACE = f"{PROJECT}/ace/target/release/ace"
GRAMMAR = f"{PROJECT}/zhs.image"
TEST_FILE = f"{PROJECT}/test_sample_500_spacy.txt"

SENTENCES = {
    54: 286, 121: 10, 161: 1, 176: 36, 208: 138, 209: 177,
    266: 5, 334: 12, 336: 2200, 375: 460, 411: 6, 419: 7752,
    490: 8, 492: 20
}

with open(TEST_FILE) as f:
    lines = [l.strip() for l in f.readlines()]

import spacy
nlp = spacy.load("zh_core_web_trf")
nlp.max_length = 2_000_000

SPLIT_PUNCT = set('。！？；，.!?;')

def split_sentence(segmented_line):
    tokens = segmented_line.split()
    chunks, current = [], []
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

def get_yy_strings(sentence):
    chunks = split_sentence(sentence)
    all_pos = []
    for chunk in chunks:
        doc = nlp(chunk)
        all_pos.append([
            {'text': t.text, 'tag': t.tag_, 'idx_start': t.idx, 'idx_end': t.idx + len(t.text)}
            for t in doc
        ])

    input_text = '\n'.join(chunks) + '\n'
    result = subprocess.run(
        [ACE, '-Ev', '-g', GRAMMAR],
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

    yy_strings = []
    for i, chunk in enumerate(chunks):
        if all_repp[i]:
            tagged = align(all_repp[i], all_pos[i])
            yy = build_yy(tagged)
        elif all_pos[i]:
            yy = fallback_yy(all_pos[i])
        else:
            yy = ""
        yy_strings.append((chunk, yy))
    return yy_strings

def extract_derivations_from_tsdb(tsdb_output):
    """Extract derivation strings from tsdb output."""
    derivations = []
    # Find all (:derivation ." ...") blocks
    # The derivation value is between (:derivation ." and the next ") (:mrs
    # But the derivation itself contains escaped quotes, so we need careful parsing

    # Split on (:result-id to get individual results
    parts = re.split(r'\(:result-id\s*\.\s*\d+\)', tsdb_output)
    for part in parts[1:]:  # skip the header part before first result
        # Extract derivation: between (:derivation ." and ") (:mrs
        m = re.search(r'\(:derivation\s*\.\s*"(.*?)"\)\s*\(:mrs', part, re.DOTALL)
        if m:
            derivations.append(m.group(1))

    return derivations

def parse_with_derivations(yy_string, max_readings=50):
    """Parse a YY string with --tsdb-stdout and extract derivations."""
    result = subprocess.run(
        [ACE, '-g', GRAMMAR, '-yy', f'-n{max_readings}', '-R', '--timeout', '60', '--tsdb-stdout'],
        input=(yy_string + '\n').encode('utf-8'), capture_output=True, timeout=180
    )

    out = result.stdout.decode('utf-8', errors='replace')
    stderr = result.stderr.decode('utf-8', errors='replace')

    derivations = extract_derivations_from_tsdb(out)

    readings = 0
    m = re.search(r'\(:readings\s*\.\s*(\d+)\)', out)
    if m:
        readings = int(m.group(1))

    return derivations, readings

results = {}

for idx in sorted(SENTENCES.keys()):
    feature_r = SENTENCES[idx]
    sentence = lines[idx]
    print(f"\n{'='*60}", file=sys.stderr)
    print(f"Processing s{idx}: {sentence}", file=sys.stderr)

    yy_pairs = get_yy_strings(sentence)
    print(f"  Chunks: {len(yy_pairs)}", file=sys.stderr)

    chunk_results = []
    for ci, (chunk_text, yy) in enumerate(yy_pairs):
        if not yy:
            chunk_results.append({'chunk': chunk_text, 'readings': 0, 'rbst': 0, 'mod': 0, 'neither': 0, 'total_checked': 0})
            continue

        max_r = min(50, feature_r + 10)
        derivs, readings = parse_with_derivations(yy, max_r)
        print(f"  Chunk {ci}: '{chunk_text}' -> {readings} readings, {len(derivs)} derivations", file=sys.stderr)

        rbst_count = 0
        mod_count = 0
        neither_count = 0
        for d in derivs:
            has_rbst = 'rbst-np-place-adp' in d
            has_mod = 'mod-head-int-aspect' in d
            if has_rbst: rbst_count += 1
            if has_mod: mod_count += 1
            if not has_rbst and not has_mod: neither_count += 1

        chunk_results.append({
            'chunk': chunk_text, 'readings': readings,
            'rbst': rbst_count, 'mod': mod_count,
            'neither': neither_count, 'total_checked': len(derivs)
        })

    results[idx] = {'sentence': sentence, 'feature_r': feature_r, 'chunks': chunk_results}

# Write output
with open('/tmp/item2_classification.txt', 'w') as out:
    for idx in sorted(results.keys()):
        r = results[idx]
        out.write(f"\ns{idx}: feature_r={r['feature_r']}\n")
        out.write(f"  Sentence: {r['sentence']}\n")

        for ci, cr in enumerate(r['chunks']):
            out.write(f"  Chunk {ci}: '{cr['chunk']}' -> {cr['readings']} readings\n")
            if cr['total_checked'] > 0:
                out.write(f"    rbst-np-place-adp: {cr['rbst']}/{cr['total_checked']}\n")
                out.write(f"    mod-head-int-aspect: {cr['mod']}/{cr['total_checked']}\n")
                out.write(f"    neither: {cr['neither']}/{cr['total_checked']}\n")

        # For multi-chunk sentences, the key question is: which chunk(s) are new?
        # A sentence gains readings when a previously-0-reading chunk becomes parseable,
        # or when a chunk gains more readings. We check ALL chunks for rule presence.

        # Aggregate: does ANY chunk use the rules?
        any_rbst = any(cr['rbst'] > 0 for cr in r['chunks'])
        any_mod = any(cr['mod'] > 0 for cr in r['chunks'])
        all_neither = all(cr['neither'] == cr['total_checked'] for cr in r['chunks'] if cr['total_checked'] > 0)

        total_rbst = sum(cr['rbst'] for cr in r['chunks'])
        total_mod = sum(cr['mod'] for cr in r['chunks'])
        total_neither = sum(cr['neither'] for cr in r['chunks'])
        total_checked = sum(cr['total_checked'] for cr in r['chunks'])

        out.write(f"  TOTAL: rbst={total_rbst}, mod={total_mod}, neither={total_neither} / {total_checked}\n")

        if total_checked == 0:
            classification = "NO_DERIVATIONS"
        elif any_rbst and any_mod:
            classification = "mixed(a+b)"
        elif any_rbst and not any_mod and total_neither == 0:
            classification = "(a) rbst-np-place-adp only"
        elif any_mod and not any_rbst and total_neither == 0:
            classification = "(b) mod-head-int-aspect only"
        elif any_rbst and total_neither > 0 and not any_mod:
            classification = "mixed(a+c)"
        elif any_mod and total_neither > 0 and not any_rbst:
            classification = "mixed(b+c)"
        elif total_neither > 0 and not any_rbst and not any_mod:
            classification = "(c) neither"
        else:
            classification = "mixed(a+b+c)"
        out.write(f"  Classification: {classification}\n")

print("\nDone!", file=sys.stderr)
