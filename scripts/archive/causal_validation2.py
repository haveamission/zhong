import json, re, random

def load(path):
    results = {}
    with open(path) as f:
        for line in f:
            r = json.loads(line)
            results[r['id']] = r
    return results

old = load('/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/data/reference-runs/results_f06eb12.jsonl')
new = load('/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/data/reference-runs/results_d6713b1.jsonl')

# Regex for lexical entries: (NUMBER ENTRY_NAME SCORE FROM TO ("surface" ...
# The entry is inside parens as a leaf node
ENTRY_RE = re.compile(r'\((\d+) (generic_\S+) \S+ \d+ \d+ \("([^"]+)"')

cases = []
for sid in sorted(old.keys()):
    if old[sid]['outcome'] != 'PARSED' or new[sid]['outcome'] != 'NO-PARSE':
        continue
    deriv = old[sid].get('derivation', '')
    if 'rbst-np-place-adp' in deriv:
        continue
    
    old_cd = old[sid].get('chunk_detail', [])
    new_cd = new[sid].get('chunk_detail', [])
    derivs = deriv.split(' ||| ') if deriv else []
    
    parsed_idx = 0
    failing_chunk_generics = []
    failing_chunk_text = []
    failing_chunk_derivs = []
    
    for i, (oc, nc) in enumerate(zip(old_cd, new_cd)):
        if oc['parsed']:
            if not nc['parsed'] and parsed_idx < len(derivs):
                chunk_deriv = derivs[parsed_idx]
                generics = [(m.group(2), m.group(3)) for m in ENTRY_RE.finditer(chunk_deriv)]
                if generics:
                    failing_chunk_generics.append(generics)
                    failing_chunk_text.append(oc['chunk'])
                    failing_chunk_derivs.append(chunk_deriv)
            parsed_idx += 1
    
    if failing_chunk_generics:
        all_generics = []
        for g_list in failing_chunk_generics:
            all_generics.extend(g_list)
        cases.append({
            'sid': sid,
            'text_raw': old[sid]['text_raw'],
            'failing_chunks': failing_chunk_text,
            'failing_derivs': failing_chunk_derivs,
            'generics': all_generics,
            'n_generics': len(all_generics)
        })

single = [c for c in cases if c['n_generics'] == 1]
multi = [c for c in cases if c['n_generics'] > 1]

print(f"Total cases with generics in failing chunk: {len(cases)}")
print(f"Single-generic: {len(single)}")
print(f"Multi-generic: {len(multi)}")

# Also count cases with NO generics in failing chunk
no_generic_cases = 0
for sid in sorted(old.keys()):
    if old[sid]['outcome'] != 'PARSED' or new[sid]['outcome'] != 'NO-PARSE':
        continue
    deriv = old[sid].get('derivation', '')
    if 'rbst-np-place-adp' in deriv:
        continue
    
    old_cd = old[sid].get('chunk_detail', [])
    new_cd = new[sid].get('chunk_detail', [])
    derivs = deriv.split(' ||| ') if deriv else []
    
    parsed_idx = 0
    has_generic_in_failing = False
    has_failing_chunk = False
    
    for i, (oc, nc) in enumerate(zip(old_cd, new_cd)):
        if oc['parsed']:
            if not nc['parsed'] and parsed_idx < len(derivs):
                has_failing_chunk = True
                chunk_deriv = derivs[parsed_idx]
                if ENTRY_RE.search(chunk_deriv):
                    has_generic_in_failing = True
            parsed_idx += 1
    
    if has_failing_chunk and not has_generic_in_failing:
        no_generic_cases += 1

print(f"Cases with NO generic in failing chunk: {no_generic_cases}")

random.seed(0)
multi_sample = random.sample(multi, min(20, len(multi)))
sample = single + multi_sample
print(f"\nSample: {len(sample)} ({len(single)} single + {len(multi_sample)} multi)")

# Save
with open('/tmp/causal_sample.json', 'w') as f:
    json.dump(sample, f, ensure_ascii=False, indent=2)

# Print summary
for c in sample[:5]:
    print(f"\nid={c['sid']} (n={c['n_generics']}): {c['text_raw'][:80]}")
    print(f"  Failing chunk: {c['failing_chunks'][0][:60]}")
    for entry, surface in c['generics']:
        print(f"  {entry} -> \"{surface}\"")
