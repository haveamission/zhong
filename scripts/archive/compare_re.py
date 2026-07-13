import json

def load(path):
    data = {}
    with open(path) as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                data[r['id']] = r
    return data

f = load('/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/data/reference-runs/results_f06eb12.jsonl')
d = load('/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/data/reference-runs/results_d6713b1.jsonl')

f_re = {id for id, r in f.items() if r['outcome'] == 'RESOURCE-EXHAUSTED'}
d_re = {id for id, r in d.items() if r['outcome'] == 'RESOURCE-EXHAUSTED'}

overlap = f_re & d_re
f_only = f_re - d_re
d_only = d_re - f_re

print(f"=== 1. f06eb12 RESOURCE-EXHAUSTED: {len(f_re)} sentences ===")
for id in sorted(f_re):
    print(f"  {id}")

print(f"\n=== 2. d6713b1 RESOURCE-EXHAUSTED: {len(d_re)} sentences ===")
for id in sorted(d_re):
    print(f"  {id}")

print(f"\n=== 3. Overlap (RE in BOTH): {len(overlap)} ===")
for id in sorted(overlap):
    print(f"  {id}")

print(f"\n=== 4. f06eb12-only RE: {len(f_only)} — their d6713b1 outcome ===")
for id in sorted(f_only):
    print(f"  {id}: d6713b1={d[id]['outcome']}, f_pedges={f[id]['pedges']}, d_pedges={d[id]['pedges']}")

print(f"\n=== 5. d6713b1-only RE: {len(d_only)} — their f06eb12 outcome ===")
for id in sorted(d_only):
    print(f"  {id}: f06eb12={f[id]['outcome']}, d_pedges={d[id]['pedges']}, f_pedges={f[id]['pedges']}")

# Split d_only by f06eb12 outcome
d_only_parsed = {id for id in d_only if f[id]['outcome'] == 'PARSED'}
d_only_noparse = {id for id in d_only if f[id]['outcome'] == 'NO-PARSE'}
d_only_other = d_only - d_only_parsed - d_only_noparse

print(f"\n=== 6. d6713b1-only RE that were PARSED in f06eb12 ({len(d_only_parsed)} regressions) ===")
for id in sorted(d_only_parsed):
    raw = f[id]['text_raw'][:80]
    print(f"  {id}: \"{raw}\"")
    print(f"    f06eb12 pedges={f[id]['pedges']}, d6713b1 pedges={d[id]['pedges']}")

print(f"\n=== 7. d6713b1-only RE that were NO-PARSE in f06eb12 ({len(d_only_noparse)}) ===")
for id in sorted(d_only_noparse):
    raw = f[id]['text_raw'][:80]
    print(f"  {id}: \"{raw}\"")
    print(f"    d6713b1 pedges={d[id]['pedges']}")

if d_only_other:
    print(f"\n=== d6713b1-only RE with OTHER f06eb12 outcome ({len(d_only_other)}) ===")
    for id in sorted(d_only_other):
        print(f"  {id}: f06eb12={f[id]['outcome']}")

# Stats
print(f"\n=== 8. Average pedges and wall_seconds for RE sentences ===")
f_re_pedges = [f[id]['pedges'] for id in f_re if f[id]['pedges'] is not None]
f_re_wall = [f[id]['wall_seconds'] for id in f_re if f[id]['wall_seconds'] is not None]
d_re_pedges = [d[id]['pedges'] for id in d_re if d[id]['pedges'] is not None]
d_re_wall = [d[id]['wall_seconds'] for id in d_re if d[id]['wall_seconds'] is not None]

print(f"  f06eb12: avg pedges={sum(f_re_pedges)/len(f_re_pedges):.0f} (n={len(f_re_pedges)}), avg wall={sum(f_re_wall)/len(f_re_wall):.2f}s (n={len(f_re_wall)})")
print(f"  d6713b1: avg pedges={sum(d_re_pedges)/len(d_re_pedges):.0f} (n={len(d_re_pedges)}), avg wall={sum(d_re_wall)/len(d_re_wall):.2f}s (n={len(d_re_wall)})")
