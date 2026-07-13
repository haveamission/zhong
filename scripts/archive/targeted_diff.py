import re, json, sys

def parse_readings(line):
    m = re.search(r'\(:readings \. (\d+)\)', line)
    return int(m.group(1)) if m else 0

def parse_pedges(line):
    m = re.search(r'\(:pedges \. (\d+)\)', line)
    return int(m.group(1)) if m else 0

indices = json.loads(open('/tmp/affected_indices.json').read())

baseline_file = '/tmp/affected_d6713b1.tsv'
batch_file = '/tmp/affected_batch1.tsv'

baseline_lines = open(baseline_file).readlines()
batch_lines = open(batch_file).readlines()

assert len(baseline_lines) == len(batch_lines) == len(indices), \
    f"Mismatch: {len(baseline_lines)} vs {len(batch_lines)} vs {len(indices)}"

gains = []
losses = []
reading_changes = []
both_parsed_deriv_changes = []

for i, (bl, btl, sid) in enumerate(zip(baseline_lines, batch_lines, indices)):
    br = parse_readings(bl)
    btr = parse_readings(btl)
    bp = parse_pedges(bl)
    btp = parse_pedges(btl)
    
    if br == 0 and btr > 0:
        gains.append((sid, btr, btp))
    elif br > 0 and btr == 0:
        losses.append((sid, br, bp))
    elif br > 0 and btr > 0:
        if br != btr:
            reading_changes.append((sid, br, btr, bp, btp))
        # Check derivation changes
        bl_deriv = bl.strip().split('\t')
        btl_deriv = btl.strip().split('\t')
        if len(bl_deriv) > 2 and len(btl_deriv) > 2:
            if bl_deriv[2] != btl_deriv[2]:
                both_parsed_deriv_changes.append((sid, bl_deriv[2][:100], btl_deriv[2][:100]))

# Count unchanged
baseline_parsed = sum(1 for bl in baseline_lines if parse_readings(bl) > 0)
batch_parsed = sum(1 for btl in batch_lines if parse_readings(btl) > 0)

print(f"=== TARGETED VALIDATION: 277 affected sentences ===")
print(f"Baseline (d6713b1): {baseline_parsed}/277 parsed")
print(f"Batch (da7c8ab8):   {batch_parsed}/277 parsed")
print(f"Net: {batch_parsed - baseline_parsed:+d}")
print()
print(f"GAINS: {len(gains)}")
for sid, r, p in gains:
    print(f"  sid={sid}: {r} reading(s), {p} pedges")
print()
print(f"LOSSES: {len(losses)}")
for sid, r, p in losses:
    print(f"  sid={sid}: had {r} reading(s), {p} pedges")
print()
print(f"READING COUNT CHANGES (both parsed): {len(reading_changes)}")
for sid, old, new, oldp, newp in reading_changes:
    print(f"  sid={sid}: {old} -> {new} readings, pedges {oldp} -> {newp}")
print()
print(f"DERIVATION CHANGES (both parsed): {len(both_parsed_deriv_changes)}")
for sid, old_d, new_d in both_parsed_deriv_changes:
    print(f"  sid={sid}")
    print(f"    old: {old_d}...")
    print(f"    new: {new_d}...")
