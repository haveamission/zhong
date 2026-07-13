import json, re

f06_path = '/Users/andy/Desktop/Projects/GrammarRuleGen/data/reference-runs/results_f06eb12.jsonl'
f06 = {}
with open(f06_path) as f:
    for line in f:
        if line.strip():
            rec = json.loads(line.strip())
            f06[rec['id']] = rec

# Detailed char-level analysis
for sid in [0, 516]:
    deriv = f06[sid].get('derivation', '')

    for m in re.finditer(r'generic_\w+', deriv):
        start = m.start()
        segment = deriv[start:start+60]
        # Show char codes
        chars = [(c, hex(ord(c))) for c in segment[:30]]
        print(f"sid={sid}: chars={chars}")
        break

# The old pattern: (generic_\w+) \S+ \d+ \d+ \(\\"([^\\]+)\\"
# This expects: ( \ " surface \ "
# Let's test with a manual string
test = r'generic_vv 0.000000 1 2 (\"有望\" 46 \"token'
print(f"\nManual test: {repr(test)}")
p = re.findall(r'(generic_\w+) \S+ \d+ \d+ \(\\"([^\\]+)\\"', test)
print(f"  matches: {p}")

# Hmm maybe the issue is that sid=516 derivation is stored differently
# Let's check if the derivation comes from a chunk separator issue
parts0 = f06[0].get('derivation', '').split('|||')
parts516 = f06[516].get('derivation', '').split('|||')
print(f"\nsid=0 has {len(parts0)} parts")
print(f"sid=516 has {len(parts516)} parts")

# For sid=516, check all parts
for i, p in enumerate(parts516):
    gens = re.findall(r'generic_\w+', p)
    print(f"  part[{i}] len={len(p)} generics={gens}")

# Try the regex on the full derivation (not split)
full = f06[516].get('derivation', '')
p_full = re.findall(r'(generic_\w+) \S+ \d+ \d+ \(\\"([^\\]+)\\"', full)
print(f"\nsid=516 full regex: {p_full}")

# The problem might be that chunk 0 derivation doesn't contain the generic
# because the derivation has a different structure
# Let me look at which part has the generic
for i, part in enumerate(parts516):
    p = re.findall(r'(generic_\w+) \S+ \d+ \d+ \(\\"([^\\]+)\\"', part)
    if p:
        print(f"  Found in part[{i}]: {p}")
