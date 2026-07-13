import json, re

f06_path = '/Users/andy/Desktop/Projects/GrammarRuleGen/data/reference-runs/results_f06eb12.jsonl'
f06 = {}
with open(f06_path) as f:
    for line in f:
        if line.strip():
            rec = json.loads(line.strip())
            f06[rec['id']] = rec

sid = 6425
deriv = f06[sid].get('derivation', '')
parts = deriv.split('|||')
print(f"Number of deriv parts: {len(parts)}")
for i, p in enumerate(parts):
    gens = re.findall(r'(generic_[\w-]+) \S+ \d+ \d+ \(\\"([^\\]+)\\"', p)
    gens = [(g, s) for g, s in gens if g not in ('generic_trait', 'generic_n_rel')]
    print(f"  part[{i}] len={len(p)} generics={gens}")

# The lost chunk is index 2, and there should be 3 parts
# Check if derivation part 2 has the relevant content
if len(parts) > 2:
    print(f"\nPart 2 (first 500 chars):")
    print(parts[2][:500])
