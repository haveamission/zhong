#!/usr/bin/env python3
"""Analyze resultative change results vs Phase 1 baseline."""
import re
import sys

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

def get_data(path):
    readings = []
    pedges = []
    derivations = []
    raw_lines = []
    for line in open(path):
        mr = re.search(r'\(:readings \. (\d+)\)', line)
        mp = re.search(r'\(:pedges \. (\d+)\)', line)
        if mr:
            readings.append(int(mr.group(1)))
            pedges.append(int(mp.group(1)) if mp else 0)
            derivations.append(extract_tsdb_field(line, 'derivation', 'mrs'))
            raw_lines.append(line.strip())
    return readings, pedges, derivations

phase1_r, phase1_p, phase1_d = get_data(sys.argv[1] if len(sys.argv) > 1 else '/tmp/sample500_phase1.tsv')
rslt_r, rslt_p, rslt_d = get_data(sys.argv[2] if len(sys.argv) > 2 else '/tmp/sample500_rslt.tsv')

p1_parsed = sum(1 for x in phase1_r if x > 0)
rs_parsed = sum(1 for x in rslt_r if x > 0)
n = len(phase1_r)

print(f"=== Parse Rates ===")
print(f"Phase 1: {p1_parsed}/{n} ({100*p1_parsed/n:.1f}%)")
print(f"Rslt:    {rs_parsed}/{n} ({100*rs_parsed/n:.1f}%)")

regressions = []
gains = []
for i, (p, r) in enumerate(zip(phase1_r, rslt_r)):
    if p > 0 and r == 0:
        regressions.append(i)
    elif p == 0 and r > 0:
        gains.append(i)

print(f"\n=== Regressions: {len(regressions)} ===")
for i in regressions:
    d = phase1_d[i]
    print(f"  s{i}: readings {phase1_r[i]} -> {rslt_r[i]}, pedges {phase1_p[i]} -> {rslt_p[i]}")
    if d:
        print(f"       baseline tree: {d[:200]}{'...' if len(d) > 200 else ''}")

print(f"\n=== Gains: {len(gains)} ===")
for i in gains:
    d = rslt_d[i]
    print(f"  s{i}: readings {phase1_r[i]} -> {rslt_r[i]}, pedges {phase1_p[i]} -> {rslt_p[i]}")
    if d:
        print(f"       new tree: {d[:200]}{'...' if len(d) > 200 else ''}")

matched_phase1_pedges = []
matched_rslt_pedges = []
for i in range(len(phase1_r)):
    if phase1_r[i] > 0 and rslt_r[i] > 0:
        matched_phase1_pedges.append(phase1_p[i])
        matched_rslt_pedges.append(rslt_p[i])

if matched_phase1_pedges:
    mp1 = sorted(matched_phase1_pedges)
    mrs = sorted(matched_rslt_pedges)
    n_m = len(mp1)
    p50_idx = n_m // 2
    p95_idx = int(n_m * 0.95)
    print(f"\n=== Chart Metrics (on {n_m} matched sentences) ===")
    print(f"         Phase1    Rslt     Delta")
    print(f"p50:     {mp1[p50_idx]:>6}  {mrs[p50_idx]:>6}  {mrs[p50_idx]-mp1[p50_idx]:>+6}")
    print(f"p95:     {mp1[p95_idx]:>6}  {mrs[p95_idx]:>6}  {mrs[p95_idx]-mp1[p95_idx]:>+6}")
    print(f"max:     {mp1[-1]:>6}  {mrs[-1]:>6}  {mrs[-1]-mp1[-1]:>+6}")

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
