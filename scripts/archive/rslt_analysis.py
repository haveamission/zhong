#!/usr/bin/env python3
"""Analyze resultative change results vs Phase 1 baseline."""
import re
import sys

def get_data(path):
    readings = []
    pedges = []
    for line in open(path):
        mr = re.search(r'\(:readings \. (\d+)\)', line)
        mp = re.search(r'\(:pedges \. (\d+)\)', line)
        if mr:
            readings.append(int(mr.group(1)))
        if mp:
            pedges.append(int(mp.group(1)))
    return readings, pedges

phase1_r, phase1_p = get_data('/tmp/sample500_phase1.tsv')
rslt_r, rslt_p = get_data('/tmp/sample500_rslt.tsv')

p1_parsed = sum(1 for x in phase1_r if x > 0)
rs_parsed = sum(1 for x in rslt_r if x > 0)

print(f"=== Parse Rates ===")
print(f"Phase 1: {p1_parsed}/500 ({100*p1_parsed/500:.1f}%)")
print(f"Rslt:    {rs_parsed}/500 ({100*rs_parsed/500:.1f}%)")

regressions = []
gains = []
for i, (p, r) in enumerate(zip(phase1_r, rslt_r)):
    if p > 0 and r == 0:
        regressions.append(i)
    elif p == 0 and r > 0:
        gains.append(i)

print(f"\n=== Regressions: {len(regressions)} ===")
for i in regressions:
    print(f"  s{i}: readings {phase1_r[i]} -> {rslt_r[i]}, pedges {phase1_p[i]} -> {rslt_p[i]}")

print(f"\n=== Gains: {len(gains)} ===")
for i in gains:
    print(f"  s{i}: readings {phase1_r[i]} -> {rslt_r[i]}, pedges {phase1_p[i]} -> {rslt_p[i]}")

# Chart metrics on matched (both-parse) sentences
matched_p1 = []
matched_rs = []
for p1, rs in zip(phase1_p, rslt_p):
    if phase1_r[len(matched_p1)] > 0 and rslt_r[len(matched_p1)] > 0:
        matched_p1.append(p1)
        matched_rs.append(rs)
    phase1_r_check = None  # just increment counter

# Redo properly
matched_phase1_pedges = []
matched_rslt_pedges = []
for i in range(len(phase1_r)):
    if phase1_r[i] > 0 and rslt_r[i] > 0:
        matched_phase1_pedges.append(phase1_p[i])
        matched_rslt_pedges.append(rslt_p[i])

if matched_phase1_pedges:
    import statistics
    mp1 = sorted(matched_phase1_pedges)
    mrs = sorted(matched_rslt_pedges)
    n = len(mp1)
    p50_idx = n // 2
    p95_idx = int(n * 0.95)
    print(f"\n=== Chart Metrics (on {n} matched sentences) ===")
    print(f"         Phase1    Rslt     Delta")
    print(f"p50:     {mp1[p50_idx]:>6}  {mrs[p50_idx]:>6}  {mrs[p50_idx]-mp1[p50_idx]:>+6}")
    print(f"p95:     {mp1[p95_idx]:>6}  {mrs[p95_idx]:>6}  {mrs[p95_idx]-mp1[p95_idx]:>+6}")
    print(f"max:     {mp1[-1]:>6}  {mrs[-1]:>6}  {mrs[-1]-mp1[-1]:>+6}")

# Target sentences
print(f"\n=== Target Sentences ===")
for i in [13, 207, 356]:
    print(f"  s{i}: readings {phase1_r[i]}->{rslt_r[i]}, pedges {phase1_p[i]}->{rslt_p[i]}")

# Pedge changes summary
increases = decreases = unchanged = 0
for i in range(len(phase1_p)):
    if phase1_r[i] > 0 and rslt_r[i] > 0:
        if rslt_p[i] > phase1_p[i]:
            increases += 1
        elif rslt_p[i] < phase1_p[i]:
            decreases += 1
        else:
            unchanged += 1
print(f"\n=== Pedge Changes (matched sentences) ===")
print(f"Increased: {increases}, Decreased: {decreases}, Unchanged: {unchanged}")
