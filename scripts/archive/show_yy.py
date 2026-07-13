#!/usr/bin/env python3.11
"""Show the YY string for a chunk, using same logic as get_deriv2.py."""
import subprocess, spacy, re, sys

ACE = '/Users/andy/Desktop/Projects/GrammarRuleGen/ace/target/release/ace'
nlp = spacy.load("zh_core_web_trf")
nlp.max_length = 2_000_000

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
chunk = sys.argv[2]

doc = nlp(chunk)
spacy_toks = [{'text': t.text, 'tag': t.tag_, 'idx_start': t.idx, 'idx_end': t.idx + len(t.text)} for t in doc]

repp = subprocess.run([ACE, '-Ev', '-g', grammar], input=chunk, capture_output=True, text=True)
repp_tokens = []
for rline in repp.stdout.strip().split('\n'):
    rline = rline.strip()
    if not rline: continue
    for m in re.finditer(r'(\S+)<(\d+):(\d+)>', rline):
        repp_tokens.append((m.group(1), int(m.group(2)), int(m.group(3))))

tagged = align(repp_tokens, spacy_toks)
yy = build_yy(tagged)
print(yy)
