import json, re, random

def load(path):
    results = {}
    with open(path) as f:
        for line in f:
            r = json.loads(line)
            results[r['id']] = r
    return results

ENTRY_RE = re.compile(r'\((\d+) (\S+) \S+ \d+ \d+ \(\\"(.+?)\\"')
GENERIC_RE = re.compile(r'\((\d+) (generic_\S+) \S+ \d+ \d+ \(\\"(.+?)\\"')

old = load('/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/data/reference-runs/results_f06eb12.jsonl')
new = load('/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/data/reference-runs/results_d6713b1.jsonl')

cases = []
no_generic_count = 0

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
    failing_generics = []
    failing_chunks = []
    failing_all_entries = []
    
    for i, (oc, nc) in enumerate(zip(old_cd, new_cd)):
        if oc['parsed']:
            if not nc['parsed'] and parsed_idx < len(derivs):
                chunk_deriv = derivs[parsed_idx]
                generics = [(m.group(2), m.group(3)) for m in GENERIC_RE.finditer(chunk_deriv)]
                all_entries = [(m.group(2), m.group(3)) for m in ENTRY_RE.finditer(chunk_deriv)]
                failing_generics.extend(generics)
                failing_chunks.append(oc['chunk'])
                failing_all_entries.extend(all_entries)
            parsed_idx += 1
    
    if failing_generics:
        cases.append({
            'sid': sid,
            'text_raw': old[sid]['text_raw'],
            'failing_chunks': failing_chunks,
            'generics': failing_generics,
            'all_entries': failing_all_entries,
            'n_generics': len(failing_generics)
        })
    elif failing_chunks:
        no_generic_count += 1

single = [c for c in cases if c['n_generics'] == 1]
multi = [c for c in cases if c['n_generics'] > 1]

print(f"Total non-rbst regressions: {len(cases) + no_generic_count}")
print(f"With generics in failing chunk: {len(cases)}")
print(f"WITHOUT generics in failing chunk: {no_generic_count}")
print(f"Single-generic: {len(single)}")
print(f"Multi-generic: {len(multi)}")

random.seed(0)
multi_sample = random.sample(multi, min(20, len(multi)))
sample = single + multi_sample

print(f"\nSample: {len(sample)} ({len(single)} single + {len(multi_sample)} multi)")

with open('/tmp/causal_sample.json', 'w') as f:
    json.dump(sample, f, ensure_ascii=False, indent=2)

print("\n=== SINGLE-GENERIC CASES ===")
for c in single:
    entry, surface = c['generics'][0]
    print(f"id={c['sid']} | {entry} -> \"{surface}\" | chunk: {c['failing_chunks'][0][:60]}")

print(f"\n=== MULTI-GENERIC SAMPLE (seed=0, n={len(multi_sample)}) ===")
for c in multi_sample:
    print(f"id={c['sid']} (n={c['n_generics']}) | chunk: {c['failing_chunks'][0][:60]}")
    for entry, surface in c['generics']:
        print(f"  {entry} -> \"{surface}\"")
