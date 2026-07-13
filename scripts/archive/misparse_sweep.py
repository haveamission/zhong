#!/usr/bin/env python3
"""Misparse signature sweep over gained sentences between f06eb12 and d6713b1."""

import json
import re
from collections import defaultdict

# Load both datasets
def load_results(path):
    results = {}
    with open(path) as f:
        for line in f:
            if line.strip():
                obj = json.loads(line)
                results[obj['id']] = obj
    return results

f06 = load_results('/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/data/reference-runs/results_f06eb12.jsonl')
d67 = load_results('/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/data/reference-runs/results_d6713b1.jsonl')

# Find gained sentences: not PARSED in f06, PARSED in d67
gained = {}
for sid in d67:
    d67_outcome = d67[sid]['outcome']
    f06_outcome = f06[sid]['outcome'] if sid in f06 else 'MISSING'
    if d67_outcome == 'PARSED' and f06_outcome != 'PARSED':
        gained[sid] = d67[sid]

print(f"=== MISPARSE SIGNATURE SWEEP: GAINED SENTENCES ===\n")
print(f"Total sentences in f06eb12: {len(f06)}")
print(f"Total sentences in d6713b1: {len(d67)}")
print(f"Total GAINED (f06!=PARSED, d67==PARSED): {len(gained)}")
print()

# Extract entries and rules from derivation
def extract_entries(deriv):
    if not deriv:
        return []
    return re.findall(r'\d+ (\S+) \S+ \d+ \d+ \("', deriv)

def extract_rules(deriv):
    if not deriv:
        return []
    return re.findall(r'\(\d+ (\S+) \S+ \d+ \d+ \(', deriv)

def extract_all_generics(entries):
    return [e for e in entries if e.startswith('generic_')]

# E4 disambiguation: check if 在_v_1 is preceded by a verb
def is_zai_v1_misparse(obj):
    """Check if 在_v_1 usage is likely a misparse.
    Returns True if likely misparse, False if likely correct."""
    deriv = obj.get('derivation', '')
    if not deriv:
        return True  # can't tell, flag it

    # Look at chunk_detail for chunks that parsed
    # Check if 在 appears after another verb in the segmented text
    text_seg = obj.get('text_seg', '')

    # Find all chunks that parsed and contain 在
    for chunk_info in obj.get('chunk_detail', []):
        if not chunk_info.get('parsed', False):
            continue
        chunk_text = chunk_info.get('chunk', '')
        tokens = chunk_text.split()
        for i, tok in enumerate(tokens):
            if tok == '在':
                # Check if preceded by a verb-like token
                # We can't know POS from text alone, but check if 在 is NOT chunk-initial
                # and the previous token looks like it could be a verb
                if i > 0:
                    # Could be V+在 resultative - likely correct
                    return False
                else:
                    # Chunk-initial 在 - likely prepositional misparse
                    return True
    return True  # default to flagging

# Run sweep
signatures = {
    'R1': [],  # rbst-np-place-adp rule
    'E1': [],  # 和_p
    'E2': [],  # 对_ij
    'E3': [],  # 对_j_1
    'E4_misparse': [],  # 在_v_1 (likely misparse)
    'E4_correct': [],   # 在_v_1 (likely correct)
    'G1': [],  # generic_vv
    'G2': [],  # generic_common-noun
    'G3': [],  # generic_jj
}
other_generics = defaultdict(list)  # generic types beyond G1-G3
all_flagged = set()
multi_hit = {}  # sentences with multiple signature hits

for sid, obj in sorted(gained.items()):
    deriv = obj.get('derivation', '')
    entries = extract_entries(deriv)
    rules = extract_rules(deriv)

    hits = []

    # R1
    if 'rbst-np-place-adp' in rules:
        signatures['R1'].append(sid)
        hits.append('R1')

    # E1
    if '和_p' in entries:
        signatures['E1'].append(sid)
        hits.append('E1')

    # E2
    if '对_ij' in entries:
        signatures['E2'].append(sid)
        hits.append('E2')

    # E3
    if '对_j_1' in entries:
        signatures['E3'].append(sid)
        hits.append('E3')

    # E4
    if '在_v_1' in entries:
        if is_zai_v1_misparse(obj):
            signatures['E4_misparse'].append(sid)
            hits.append('E4_misparse')
        else:
            signatures['E4_correct'].append(sid)
            # Don't flag correct uses

    # Generics
    generics = extract_all_generics(entries)
    generic_types_seen = set()
    for g in generics:
        generic_types_seen.add(g)

    if 'generic_vv' in generic_types_seen:
        signatures['G1'].append(sid)
        hits.append('G1')
    if 'generic_common-noun' in generic_types_seen:
        signatures['G2'].append(sid)
        hits.append('G2')
    if 'generic_jj' in generic_types_seen:
        signatures['G3'].append(sid)
        hits.append('G3')

    for g in generic_types_seen:
        if g not in ('generic_vv', 'generic_common-noun', 'generic_jj'):
            other_generics[g].append(sid)
            hits.append(g)

    if hits:
        all_flagged.add(sid)
    if len(hits) > 1:
        multi_hit[sid] = hits

# Report
print(f"=== SIGNATURE COUNTS ===\n")
for sig_name in ['R1', 'E1', 'E2', 'E3', 'E4_misparse', 'E4_correct']:
    count = len(signatures[sig_name])
    print(f"  {sig_name}: {count} sentences")

print()
print(f"  G1 (generic_vv): {len(signatures['G1'])} sentences")
print(f"  G2 (generic_common-noun): {len(signatures['G2'])} sentences")
print(f"  G3 (generic_jj): {len(signatures['G3'])} sentences")
print()
if other_generics:
    print(f"  Other generic types:")
    for gtype, sids in sorted(other_generics.items(), key=lambda x: -len(x[1])):
        print(f"    {gtype}: {len(sids)} sentences")
print()

# Any-generic count
any_generic = set()
for sids in [signatures['G1'], signatures['G2'], signatures['G3']]:
    any_generic.update(sids)
for sids in other_generics.values():
    any_generic.update(sids)
print(f"  Any generic entry: {len(any_generic)} sentences")
print()

print(f"=== SUMMARY ===\n")
print(f"  Total GAINED: {len(gained)}")
print(f"  Total FLAGGED (any signature hit): {len(all_flagged)}")
print(f"  Total CLEAN (no signature hit): {len(gained) - len(all_flagged)}")
print(f"  Flag rate: {100*len(all_flagged)/len(gained):.1f}%")
print()

# Misparse-specific flags (R1, E1-E4_misparse only, excluding generics-only)
misparse_flagged = set()
for sig in ['R1', 'E1', 'E2', 'E3', 'E4_misparse']:
    misparse_flagged.update(signatures[sig])
print(f"  Misparse-specific flags (R1+E1-E4): {len(misparse_flagged)}")
print(f"  Generic-only flags: {len(all_flagged - misparse_flagged)}")
print()

# E1 details
print(f"=== E1 (和_p) — first 10 flagged sentences ===\n")
for sid in signatures['E1'][:10]:
    obj = gained[sid]
    print(f"  id={sid}: {obj['text_raw'][:120]}")
print()

# E2 details
print(f"=== E2 (对_ij) — all flagged sentences ===\n")
for sid in signatures['E2']:
    obj = gained[sid]
    print(f"  id={sid}: {obj['text_raw'][:120]}")
print()

# E3 details
print(f"=== E3 (对_j_1) — all flagged sentences ===\n")
for sid in signatures['E3']:
    obj = gained[sid]
    print(f"  id={sid}: {obj['text_raw'][:120]}")
print()

# E4 details
print(f"=== E4 (在_v_1) — misparse-flagged sentences ===\n")
for sid in signatures['E4_misparse']:
    obj = gained[sid]
    print(f"  id={sid}: {obj['text_raw'][:120]}")
print()
print(f"=== E4 (在_v_1) — correct-use sentences (not flagged) ===\n")
for sid in signatures['E4_correct']:
    obj = gained[sid]
    print(f"  id={sid}: {obj['text_raw'][:120]}")
print()

# Multi-hit
print(f"=== MULTIPLE SIGNATURE HITS ({len(multi_hit)} sentences) ===\n")
for sid, hits in sorted(multi_hit.items()):
    obj = gained[sid]
    print(f"  id={sid} [{', '.join(hits)}]: {obj['text_raw'][:100]}")
print()

# R1 check
print(f"=== R1 (rbst-np-place-adp) check ===\n")
if signatures['R1']:
    print(f"  WARNING: {len(signatures['R1'])} sentences still use rbst-np-place-adp!")
    for sid in signatures['R1']:
        print(f"    id={sid}: {gained[sid]['text_raw'][:120]}")
else:
    print(f"  Confirmed: 0 sentences use rbst-np-place-adp (rule was removed)")
