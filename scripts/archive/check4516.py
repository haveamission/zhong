import json, re

f06_path = '/Users/andy/Desktop/Projects/GrammarRuleGen/data/reference-runs/results_f06eb12.jsonl'
f06 = {}
with open(f06_path) as f:
    for line in f:
        if line.strip():
            rec = json.loads(line.strip())
            f06[rec['id']] = rec

deriv = f06[4516].get('derivation', '')
# Find ALL generics
matches = re.findall(r'(generic_[\w-]+) \S+ \d+ \d+ \(\\"([^\\]+)\\"', deriv)
matches = [(g, s) for g, s in matches if g not in ('generic_trait', 'generic_n_rel')]
print(f"All generics in sid=4516: {matches}")

# Also check chunk details
for c in f06[4516].get('chunk_detail', []):
    print(f"  chunk: {c['chunk'][:60]}  parsed={c['parsed']}")
