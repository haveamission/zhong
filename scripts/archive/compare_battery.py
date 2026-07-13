import re, sys

def extract_tsdb_field(raw, field, next_field):
    start = raw.find(f'(:{field} .')
    if start < 0:
        return ''
    end = raw.find(f'(:{next_field} ', start)
    if end < 0:
        return ''
    val = raw[start + len(f'(:{field} '):end].strip()
    if val.endswith(')'):
        val = val[:-1].rstrip()
    return val

def parse_tsdb(path):
    results = {}
    idx = 0
    with open(path) as f:
        for line in f:
            m = re.search(r'\(:readings \. (\d+)\)', line)
            if m:
                results[idx] = {
                    'parsed': int(m.group(1)) > 0,
                    'readings': int(m.group(1)),
                    'derivation': extract_tsdb_field(line, 'derivation', 'mrs'),
                    'mrs': extract_tsdb_field(line, 'mrs', 'flags'),
                    'raw': line.strip(),
                }
                idx += 1
    return results

baseline_path = sys.argv[1]
new_path = sys.argv[2]

baseline = parse_tsdb(baseline_path)
new = parse_tsdb(new_path)

total = len(new)
baseline_parsed = sum(1 for v in baseline.values() if v['parsed'])
new_parsed = sum(1 for v in new.values() if v['parsed'])

gained = []
lost = []
for i in sorted(new.keys()):
    if i in baseline:
        if new[i]['parsed'] and not baseline[i]['parsed']:
            gained.append(i)
        elif baseline[i]['parsed'] and not new[i]['parsed']:
            lost.append(i)

print(f"Baseline: {baseline_parsed}/{len(baseline)}")
print(f"New:      {new_parsed}/{total}")
print(f"Gained:   {len(gained)} — {gained[:20]}{'...' if len(gained) > 20 else ''}")
print(f"Lost:     {len(lost)} — {lost[:20]}{'...' if len(lost) > 20 else ''}")
print(f"Net:      {'+' if new_parsed >= baseline_parsed else ''}{new_parsed - baseline_parsed}")

if lost:
    print(f"\n=== Lost Derivations (baseline) ===")
    for i in lost:
        d = baseline[i]['derivation']
        print(f"  s{i}: {d[:200]}{'...' if len(d) > 200 else ''}" if d else f"  s{i}: (no derivation in baseline)")

if gained:
    print(f"\n=== Gained Derivations (new) ===")
    for i in gained:
        d = new[i]['derivation']
        print(f"  s{i}: {d[:200]}{'...' if len(d) > 200 else ''}" if d else f"  s{i}: (no derivation in new)")
