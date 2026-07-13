import json, re

f06_path = '/Users/andy/Desktop/Projects/GrammarRuleGen/data/reference-runs/results_f06eb12.jsonl'
f06 = {}
with open(f06_path) as f:
    for line in f:
        if line.strip():
            rec = json.loads(line.strip())
            f06[rec['id']] = rec

# Fix: use [\w-]+ instead of \w+ to include hyphens in generic names
# Also need to exclude generic_trait, generic_n_rel etc (these are in token features)
# The actual generic entry names: generic_vv, generic_va, generic_jj, generic_common-noun,
# generic_name, generic_ij, generic_pu, generic_card, generic_num_ne, generic_year_ne, generic_time_noun_ne

deriv = f06[516].get('derivation', '')

# Pattern with hyphen support
p = re.findall(r'(generic_[\w-]+) \S+ \d+ \d+ \(\\"([^\\]+)\\"', deriv)
print(f"sid=516 with hyphen pattern: {p}")

# Also test sid=0
deriv0 = f06[0].get('derivation', '')
p0 = re.findall(r'(generic_[\w-]+) \S+ \d+ \d+ \(\\"([^\\]+)\\"', deriv0)
print(f"sid=0 with hyphen pattern: {p0}")

# Test a few more sids
for sid in [38, 2824, 3064, 3141]:
    d = f06.get(sid, {}).get('derivation', '')
    p = re.findall(r'(generic_[\w-]+) \S+ \d+ \d+ \(\\"([^\\]+)\\"', d)
    gens_found = re.findall(r'generic_[\w-]+', d)
    # Filter out generic_trait and generic_n_rel
    gens_found = [g for g in gens_found if g not in ('generic_trait', 'generic_n_rel')]
    print(f"sid={sid}: regex_matches={p} all_generic_names={gens_found[:5]}")
