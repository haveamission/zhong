#!/usr/bin/env python3.11
"""Batch derivation extraction and misparse checking for gained sentences."""
import subprocess, spacy, re, sys, json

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

grammar = sys.argv[1]
sent_file = sys.argv[2]

MISPARSE_PATTERNS = [
    ('rbst-np-place-adp', 'rbst locative'),
    ('在_v_1', 'zai-as-verb'),
    ('在_v_2', 'zai-as-verb'),
    ('和_p ', 'he-as-prep'),
]

sentences = [l.strip() for l in open(sent_file) if l.strip()]
print(f"Processing {len(sentences)} sentences...", file=sys.stderr)

for si, sentence in enumerate(sentences):
    chunks = split_sentence(sentence)
    all_derivs = []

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
            all_derivs.append((ci, chunk, out))

    flags = []
    full_deriv = ' '.join(d[2] for d in all_derivs)
    for pattern, label in MISPARSE_PATTERNS:
        if pattern in full_deriv:
            flags.append(label)

    # Extract lexical entries used
    lex_entries = re.findall(r'\d+ (\S+) \S+ \d+ \d+ \("', full_deriv)
    generic_count = sum(1 for e in lex_entries if e.startswith('generic_'))

    status = 'CLEAN' if not flags else 'FLAG:' + ','.join(flags)
    print(f"s{si}|{status}|generics={generic_count}|{sentence[:60]}")

    if (si + 1) % 10 == 0:
        print(f"  Processed {si+1}/{len(sentences)}...", file=sys.stderr)
