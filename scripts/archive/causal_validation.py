#!/usr/bin/env python3.11
"""Causal validation of lexical-blocking partition: extract 50 single-generic + 20 multi-generic cases."""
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

# Identify 154 non-rbst regressions and extract generics from failing chunks
cases = []
for sid in sorted(old.keys()):
    if old[sid]['outcome'] != 'PARSED' or new[sid]['outcome'] != 'NO-PARSE':
        continue
    deriv = old[sid].get('derivation', '')
    if 'rbst-np-place-adp' in deriv:
        continue
    
    # Find failing chunk(s) in d6713b1
    old_cd = old[sid].get('chunk_detail', [])
    new_cd = new[sid].get('chunk_detail', [])
    derivs = deriv.split(' ||| ') if deriv else []
    
    # Map parsed chunks to derivation segments
    parsed_idx = 0
    failing_chunk_generics = []
    failing_chunk_text = []
    failing_chunk_derivs = []
    
    for i, (oc, nc) in enumerate(zip(old_cd, new_cd)):
        if oc['parsed']:
            if not nc['parsed'] and parsed_idx < len(derivs):
                chunk_deriv = derivs[parsed_idx]
                # Extract generic entries with surface forms
                # Pattern: NUMBER ENTRY_NAME SCORE FROM TO ("surface")
                generics = re.findall(r'\d+ (generic_\S+) \S+ \d+ \d+ \("([^"]+)"\)', chunk_deriv)
                if generics:
                    failing_chunk_generics.append(generics)
                    failing_chunk_text.append(oc['chunk'])
                    failing_chunk_derivs.append(chunk_deriv)
            if oc['parsed']:
                parsed_idx += 1
    
    if failing_chunk_generics:
        # Flatten generics across failing chunks
        all_generics = []
        for g_list in failing_chunk_generics:
            all_generics.extend(g_list)
        
        cases.append({
            'sid': sid,
            'text_raw': old[sid]['text_raw'],
            'failing_chunks': failing_chunk_text,
            'failing_derivs': failing_chunk_derivs,
            'generics': all_generics,  # list of (entry_name, surface_form)
            'n_generics': len(all_generics)
        })

# Partition into single-generic and multi-generic
single = [c for c in cases if c['n_generics'] == 1]
multi = [c for c in cases if c['n_generics'] > 1]

print(f"Total cases: {len(cases)}")
print(f"Single-generic: {len(single)}")
print(f"Multi-generic: {len(multi)}")

# Select sample
random.seed(0)
multi_sample = random.sample(multi, min(20, len(multi)))

sample = single + multi_sample
print(f"\nSample size: {len(sample)} ({len(single)} single + {len(multi_sample)} multi)")

# Output the sample details
print("\n=== SAMPLE CASES ===")
for c in sample:
    print(f"\n--- id={c['sid']} (n_generics={c['n_generics']}) ---")
    print(f"Text: {c['text_raw'][:120]}")
    for i, chunk in enumerate(c['failing_chunks']):
        print(f"Failing chunk: {chunk}")
    for entry, surface in c['generics']:
        print(f"  Generic: {entry} -> \"{surface}\"")

# Save sample for next step
with open('/tmp/causal_sample.json', 'w') as f:
    json.dump(sample, f, ensure_ascii=False, indent=2)
