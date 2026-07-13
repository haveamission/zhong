import re, sys

def parse_tsdb(path):
    results = {}
    idx = 0
    with open(path) as f:
        for line in f:
            m = re.search(r'\(:readings \. (\d+)\)', line)
            if m:
                results[idx] = int(m.group(1)) > 0
                idx += 1
    return results

baseline_path = sys.argv[1]
new_path = sys.argv[2]

baseline = parse_tsdb(baseline_path)
new = parse_tsdb(new_path)

total = len(new)
baseline_parsed = sum(1 for v in baseline.values() if v)
new_parsed = sum(1 for v in new.values() if v)

gained = []
lost = []
for i in sorted(new.keys()):
    if i in baseline:
        if new[i] and not baseline[i]:
            gained.append(i)
        elif baseline[i] and not new[i]:
            lost.append(i)

print(f"Baseline: {baseline_parsed}/{len(baseline)}")
print(f"New:      {new_parsed}/{total}")
print(f"Gained:   {len(gained)} — {gained[:20]}{'...' if len(gained) > 20 else ''}")
print(f"Lost:     {len(lost)} — {lost[:20]}{'...' if len(lost) > 20 else ''}")
print(f"Net:      {'+' if new_parsed >= baseline_parsed else ''}{new_parsed - baseline_parsed}")
