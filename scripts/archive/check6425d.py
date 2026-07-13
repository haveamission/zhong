import json, re

f06_path = '/Users/andy/Desktop/Projects/GrammarRuleGen/data/reference-runs/results_f06eb12.jsonl'
f06 = {}
with open(f06_path) as f:
    for line in f:
        if line.strip():
            rec = json.loads(line.strip())
            f06[rec['id']] = rec

deriv = f06[6425].get('derivation', '')
parts = deriv.split('|||')
p2 = parts[2]

# Use more permissive pattern: (\" OR (" before the surface
gens = re.findall(r'(generic_[\w-]+) \S+ \d+ \d+ \(\\?"([^"\\]+)', p2)
gens = [(g, s) for g, s in gens if g not in ('generic_trait', 'generic_n_rel')]
print(f"Permissive pattern: {gens}")

# Check lexicon for these
from collections import defaultdict
lexicon = defaultdict(list)
for lf in [
    '/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/cmn/zhs/lexicon-new-confident.tdl',
    '/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/cmn/zhs/lexicon.tdl',
    '/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/cmn/zhs/lexicon-core.tdl',
]:
    try:
        with open(lf) as f:
            content = f.read()
    except FileNotFoundError:
        continue
    lines = content.split('\n')
    entry = None
    etype = None
    for line in lines:
        s = line.strip()
        if s.startswith(';'):
            continue
        m = re.match(r'^(\S+)\s*:=\s*(\S+)\s*&', s)
        if m:
            entry = m.group(1)
            etype = m.group(2)
        sm = re.search(r'STEM\s*<\s*"([^"]+)"\s*>', s)
        if sm and entry and etype:
            lexicon[sm.group(1)].append((entry, etype))

for g, s in gens:
    entries = lexicon.get(s, [])
    print(f"  {g} '{s}' -> {entries}")
