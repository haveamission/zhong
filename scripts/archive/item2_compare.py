#!/usr/bin/env python3.11
"""Compare Item 2 baseline vs feature uncapped reading counts."""
import re, sys

indices = [5, 12, 16, 50, 54, 103, 121, 132, 147, 155, 161, 164, 167, 176, 180, 189, 196, 207, 208, 209, 239, 241, 242, 259, 266, 267, 274, 275, 279, 307, 315, 319, 320, 334, 336, 343, 351, 370, 372, 375, 410, 411, 415, 419, 443, 482, 487, 490, 492]

def parse_tsv(filepath):
    results = {}
    with open(filepath) as f:
        for line in f:
            m_idx = re.match(r'\((\d+)\)', line)
            m_r = re.search(r'\(:readings \. (\d+)\)', line)
            m_pe = re.search(r'\(:pedges \. (\d+)\)', line)
            if m_idx and m_r:
                idx = int(m_idx.group(1))
                readings = int(m_r.group(1))
                pedges = int(m_pe.group(1)) if m_pe else 0
                results[idx] = (readings, pedges)
    return results

baseline = parse_tsv(sys.argv[1])
feature = parse_tsv(sys.argv[2])

print(f"{'Idx':>4} {'SentIdx':>7} {'Base_r':>6} {'Feat_r':>6} {'Base_pe':>7} {'Feat_pe':>7} {'Delta_r':>7} {'Delta_pe':>8}")
print("-" * 70)

changed = []
for i, sent_idx in enumerate(indices):
    b_r, b_pe = baseline.get(i, (0, 0))
    f_r, f_pe = feature.get(i, (0, 0))
    delta_r = f_r - b_r
    delta_pe = f_pe - b_pe
    marker = " *" if delta_r != 0 else ""
    print(f"{i:>4} {sent_idx:>7} {b_r:>6} {f_r:>6} {b_pe:>7} {f_pe:>7} {delta_r:>+7} {delta_pe:>+8}{marker}")
    if delta_r != 0:
        changed.append((i, sent_idx, b_r, f_r, b_pe, f_pe))

print(f"\nTotal: {len(indices)} sentences, {len(changed)} with reading count changes")
print("\nChanged sentences:")
for i, sent_idx, b_r, f_r, b_pe, f_pe in changed:
    print(f"  s{sent_idx}: r={b_r}→{f_r}, pe={b_pe}→{f_pe}")
