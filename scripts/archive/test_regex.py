import json, re

f06_path = '/Users/andy/Desktop/Projects/GrammarRuleGen/data/reference-runs/results_f06eb12.jsonl'
f06 = {}
with open(f06_path) as f:
    for line in f:
        if line.strip():
            rec = json.loads(line.strip())
            f06[rec['id']] = rec

# Test on two sids: 0 (has generics) and 516 (has generics but old regex misses)
for sid in [0, 516]:
    deriv = f06[sid].get('derivation', '')

    # Old pattern
    p_old = re.findall(r'(generic_\w+) \S+ \d+ \d+ \(\\"([^\\]+)\\"', deriv)

    # Find the actual character sequence around generic entries
    for m in re.finditer(r'generic_\w+', deriv):
        start = m.start()
        segment = deriv[start:start+80]
        print(f"sid={sid}: {repr(segment[:80])}")
        break  # just first one

    # Try broader pattern - match generic_ then anything up to the surface in parens
    p_new = re.findall(r'(generic_\w+) \S+ \d+ \d+ \(\\*"([^"\\]+)', deriv)

    print(f"  sid={sid} old_regex={len(p_old)} new_regex={len(p_new)}")
    if p_new:
        print(f"  matches: {p_new[:3]}")
    print()
