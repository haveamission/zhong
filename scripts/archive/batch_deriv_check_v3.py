#!/usr/bin/env python3.11
"""Batch derivation extraction and misparse checking for gained sentences.
V3: Token-based matching + 对 misparse family + derivation output for flagged."""
import subprocess, spacy, re, sys, json, os

ACE = '/Users/andy/Desktop/Projects/GrammarRuleGen/ace/target/release/ace'
SPLIT_PUNCT = set('。！？；，.!?;')

nlp = spacy.load("zh_core_web_trf")
nlp.max_length = 2_000_000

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

def extract_lex_entries(derivation_text):
    """Extract lexical entry names as discrete tokens from derivation tree."""
    return re.findall(r'\d+ (\S+) \S+ \d+ \d+ \("', derivation_text)

def extract_rule_names(derivation_text):
    """Extract rule names from derivation tree (non-leaf nodes)."""
    return re.findall(r'\(\d+ (\S+) \S+ \d+ \d+ \(', derivation_text)

# Misparse rule patterns (checked in rule names)
MISPARSE_RULES = [
    'rbst-np-place-adp',
]

# Misparse lexical entry patterns (checked in entry names)
MISPARSE_ENTRIES = {
    '在_v_1': 'zai-as-verb',
    '在_v_2': 'zai-as-verb',
    '和_p': 'he-as-prep',
    '对_j_1': 'dui-as-adj',
    '对_ij': 'dui-as-interjection',
}

grammar = sys.argv[1]
sent_file = sys.argv[2]
deriv_dir = sys.argv[3] if len(sys.argv) > 3 else '/tmp/derivations'

os.makedirs(deriv_dir, exist_ok=True)

sentences = [l.strip() for l in open(sent_file) if l.strip()]
print(f"Processing {len(sentences)} sentences...", file=sys.stderr)

results = []

for si, sentence in enumerate(sentences):
    chunks = split_sentence(sentence)
    all_entries = []
    all_rules = []
    all_derivs = []
    chunk_derivs = []  # (chunk_idx, chunk_text, derivation)

    for ci, chunk in enumerate(chunks):
        doc = nlp(chunk)
        spacy_toks = [{'text': t.text, 'tag': t.tag_, 'idx_start': t.idx, 'idx_end': t.idx + len(t.text)} for t in doc]

        repp = subprocess.run([ACE, '-Ev', '-g', grammar], input=chunk, capture_output=True, text=True)
        repp_tokens = []
        for rline in repp.stdout.strip().split('\n'):
            rline = rline.strip()
            if not rline: continue
            for m in re.finditer(r'(\S+)<(\d+):(\d+)>', rline):
                repp_tokens.append((m.group(1), int(m.group(2)), int(m.group(3))))

        if repp_tokens:
            tagged = align(repp_tokens, spacy_toks)
            yy = build_yy(tagged)
        else:
            continue

        proc = subprocess.run(
            [ACE, '-g', grammar, '-yy', '-n1', '--timeout', '30'],
            input=yy.encode('utf-8'), stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        out = proc.stdout.decode('utf-8', errors='replace').strip()
        if out:
            all_derivs.append(out)
            entries = extract_lex_entries(out)
            rules = extract_rule_names(out)
            all_entries.extend(entries)
            all_rules.extend(rules)
            chunk_derivs.append((ci, chunk, out, entries))

    # Check for misparse patterns
    flags = []
    flag_details = []

    # Check rules
    for rule in all_rules:
        if rule in MISPARSE_RULES:
            flags.append(f"rule:{rule}")
            flag_details.append(f"  RULE: {rule}")

    # Check lexical entries
    for entry in all_entries:
        if entry in MISPARSE_ENTRIES:
            label = MISPARSE_ENTRIES[entry]
            flags.append(f"{label}({entry})")
            # Find which chunk contains this entry
            for ci, chunk, deriv, chunk_entries in chunk_derivs:
                if entry in chunk_entries:
                    flag_details.append(f"  ENTRY: {entry} → {label} in chunk {ci}: {chunk[:80]}")
                    break

    generic_count = sum(1 for e in all_entries if e.startswith('generic_'))

    status = 'CLEAN' if not flags else 'FLAG:' + ','.join(flags)
    result_line = f"s{si}|{status}|generics={generic_count}|entries={len(all_entries)}|{sentence[:80]}"
    print(result_line)
    results.append((si, status, flags, sentence))

    # Dump derivations for flagged sentences
    if flags:
        with open(f"{deriv_dir}/s{si}_flagged.txt", 'w') as f:
            f.write(f"Sentence: {sentence}\n")
            f.write(f"Flags: {', '.join(flags)}\n\n")
            for ci, chunk, deriv, entries in chunk_derivs:
                f.write(f"--- Chunk {ci}: {chunk} ---\n")
                f.write(f"Entries: {', '.join(entries)}\n")
                f.write(f"Derivation: {deriv}\n\n")

    if (si + 1) % 10 == 0:
        print(f"  Processed {si+1}/{len(sentences)}...", file=sys.stderr)

# Summary
print("\n=== SUMMARY ===", file=sys.stderr)
flagged = [r for r in results if r[2]]
clean = [r for r in results if not r[2]]
print(f"Total: {len(results)}, CLEAN: {len(clean)}, FLAGGED: {len(flagged)}", file=sys.stderr)
for si, status, flags, sent in flagged:
    print(f"  s{si}: {', '.join(flags)} | {sent[:60]}", file=sys.stderr)
