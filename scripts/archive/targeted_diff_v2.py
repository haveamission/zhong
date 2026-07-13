import re, json, sys

def parse_readings(line):
    m = re.search(r'\(:readings \. (\d+)\)', line)
    return int(m.group(1)) if m else 0

def parse_pedges(line):
    m = re.search(r'\(:pedges \. (\d+)\)', line)
    return int(m.group(1)) if m else 0

def extract_derivation(line):
    m = re.search(r'\(:derivation \. "(.*?)"\)', line)
    return m.group(1) if m else ""

def extract_lex_entries(deriv):
    return re.findall(r'\d+ ([\w-]+) \w+ \d+ \d+ \("', deriv)

def extract_rules(deriv):
    return re.findall(r'\(\d+ ([\w-]+) \w+ \d+ \d+ \(', deriv)

indices = json.loads(open('/tmp/affected_indices.json').read())

baseline_lines = open('/tmp/affected_d6713b1.tsv').readlines()
batch_lines = open('/tmp/affected_batch1.tsv').readlines()

assert len(baseline_lines) == len(batch_lines) == len(indices), \
    f"Mismatch: {len(baseline_lines)} vs {len(batch_lines)} vs {len(indices)}"

# Load raw sentences for context
raw_sents = open('/tmp/affected_raw.txt').readlines()

gains = []
losses = []
reading_changes = []
deriv_changes = []

for i, (bl, btl, sid) in enumerate(zip(baseline_lines, batch_lines, indices)):
    br = parse_readings(bl)
    btr = parse_readings(btl)
    bp = parse_pedges(bl)
    btp = parse_pedges(btl)
    raw = raw_sents[i].strip() if i < len(raw_sents) else ""
    
    if br == 0 and btr > 0:
        bd = extract_derivation(btl)
        gains.append({"sid": sid, "readings": btr, "pedges": btp, "text": raw, 
                      "entries": extract_lex_entries(bd), "rules": extract_rules(bd),
                      "deriv_snippet": bd[:300]})
    elif br > 0 and btr == 0:
        losses.append({"sid": sid, "old_readings": br, "old_pedges": bp, "text": raw})
    elif br > 0 and btr > 0:
        if br != btr:
            reading_changes.append({"sid": sid, "old": br, "new": btr, "text": raw})
        old_d = extract_derivation(bl)
        new_d = extract_derivation(btl)
        if old_d != new_d and old_d and new_d:
            old_entries = set(extract_lex_entries(old_d))
            new_entries = set(extract_lex_entries(new_d))
            added = new_entries - old_entries
            removed = old_entries - new_entries
            if added or removed:
                deriv_changes.append({
                    "sid": sid, "text": raw,
                    "added_entries": sorted(added),
                    "removed_entries": sorted(removed)
                })

baseline_parsed = sum(1 for bl in baseline_lines if parse_readings(bl) > 0)
batch_parsed = sum(1 for btl in batch_lines if parse_readings(btl) > 0)

print(f"=== TARGETED VALIDATION: 277 affected sentences ===")
print(f"Baseline (d6713b1): {baseline_parsed}/277 parsed")
print(f"Batch (da7c8ab8):   {batch_parsed}/277 parsed")
print(f"Net: {batch_parsed - baseline_parsed:+d}")
print()

print(f"=== GAINS: {len(gains)} ===")
for g in gains:
    print(f"  sid={g['sid']}: {g['readings']} reading(s), {g['pedges']} pedges")
    print(f"    text: {g['text'][:80]}")
    print(f"    entries: {g['entries']}")
    print(f"    deriv: {g['deriv_snippet'][:200]}")
    print()

print(f"=== LOSSES: {len(losses)} ===")
for l in losses:
    print(f"  sid={l['sid']}: had {l['old_readings']} reading(s), {l['old_pedges']} pedges")
    print(f"    text: {l['text'][:80]}")
    print()

print(f"=== READING COUNT CHANGES: {len(reading_changes)} ===")
for rc in reading_changes:
    print(f"  sid={rc['sid']}: {rc['old']} -> {rc['new']} readings — {rc['text'][:60]}")

print(f"\n=== DERIVATION CHANGES (both parsed): {len(deriv_changes)} ===")
for dc in deriv_changes:
    print(f"  sid={dc['sid']}: {dc['text'][:60]}")
    if dc['added_entries']:
        print(f"    +entries: {dc['added_entries']}")
    if dc['removed_entries']:
        print(f"    -entries: {dc['removed_entries']}")
    print()
