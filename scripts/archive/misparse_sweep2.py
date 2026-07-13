#!/usr/bin/env python3
"""Misparse signature sweep over gained sentences between f06eb12 and d6713b1."""

import json
import re
from collections import defaultdict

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

# Find gained sentences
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

# The derivation format is:
# Lexical: (NUM entry_name SCORE FROM TO (\"surface\" ...))
# Rule: (NUM rule_name SCORE FROM TO (child...))
# The key difference: lexical entries have (\"  after the span, rules have ( followed by another derivation node

def extract_entries(deriv):
    """Extract lexical entry names from derivation string."""
    if not deriv:
        return []
    # Lexical entries: number name score from to (\"surface\"
    # The escaped quote in JSON becomes \" in the actual string
    return re.findall(r'\d+ (\S+) \S+ \d+ \d+ \(\\"', deriv)

def extract_rules(deriv):
    """Extract rule names from derivation string."""
    if not deriv:
        return []
    # Rules: (number name score from to (child
    # Child starts with ( followed by a digit (another derivation node)
    return re.findall(r'\(\d+ (\S+) \S+ \d+ \d+ \(\d', deriv)

def extract_all_generics(entries):
    return [e for e in entries if e.startswith('generic_')]

# E4 disambiguation
def is_zai_v1_misparse(obj):
    """Check if 在_v_1 usage is likely a misparse."""
    for chunk_info in obj.get('chunk_detail', []):
        if not chunk_info.get('parsed', False):
            continue
        chunk_text = chunk_info.get('chunk', '')
        tokens = chunk_text.split()
        for i, tok in enumerate(tokens):
            if tok == '在':
                if i > 0:
                    return False  # V+在 resultative - likely correct
                else:
                    return True   # Chunk-initial - likely prepositional misparse
    return True

# Verify regexes work on first gained sentence
for sid in sorted(gained):
    deriv = gained[sid].get('derivation', '')
    if deriv and len(deriv) > 50:
        entries = extract_entries(deriv)
        rules = extract_rules(deriv)
        print(f"DEBUG: ID={sid}, entries={entries[:5]}, rules={rules[:5]}")
        break
print()

# Run sweep
signatures = {
    'R1': [], 'E1': [], 'E2': [], 'E3': [],
    'E4_misparse': [], 'E4_correct': [],
    'G1': [], 'G2': [], 'G3': [],
}
other_generics = defaultdict(list)
all_flagged = set()
multi_hit = {}

for sid, obj in sorted(gained.items()):
    deriv = obj.get('derivation', '')
    entries = extract_entries(deriv)
    rules = extract_rules(deriv)

    hits = []

    if 'rbst-np-place-adp' in rules:
        signatures['R1'].append(sid)
        hits.append('R1')

    if '和_p' in entries:
        signatures['E1'].append(sid)
        hits.append('E1')

    if '对_ij' in entries:
        signatures['E2'].append(sid)
        hits.append('E2')

    if '对_j_1' in entries:
        signatures['E3'].append(sid)
        hits.append('E3')

    if '在_v_1' in entries:
        if is_zai_v1_misparse(obj):
            signatures['E4_misparse'].append(sid)
            hits.append('E4_misparse')
        else:
            signatures['E4_correct'].append(sid)

    generic_types_seen = set(extract_all_generics(entries))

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

# Also check for rule matches by scanning for rule names containing rbst-np-place-adp
# in case the regex is slightly off for rules
r1_alt = []
for sid, obj in gained.items():
    deriv = obj.get('derivation', '')
    if 'rbst-np-place-adp' in deriv:
        r1_alt.append(sid)

print(f"=== SIGNATURE COUNTS ===\n")
for sig_name in ['R1', 'E1', 'E2', 'E3', 'E4_misparse', 'E4_correct']:
    count = len(signatures[sig_name])
    print(f"  {sig_name}: {count} sentences")
if r1_alt:
    print(f"  R1 (alt string search): {len(r1_alt)} sentences")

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

misparse_flagged = set()
for sig in ['R1', 'E1', 'E2', 'E3', 'E4_misparse']:
    misparse_flagged.update(signatures[sig])
print(f"  Misparse-specific flags (R1+E1-E4): {len(misparse_flagged)}")
print(f"  Generic-only flags: {len(all_flagged - misparse_flagged)}")
print()

# E1 details
print(f"=== E1 (和_p) — first 10 flagged sentences ===\n")
for sid in signatures['E1'][:10]:
    print(f"  id={sid}: {gained[sid]['text_raw'][:120]}")
print()

# E2 details
print(f"=== E2 (对_ij) — all flagged sentences ===\n")
for sid in signatures['E2']:
    print(f"  id={sid}: {gained[sid]['text_raw'][:120]}")
print()

# E3 details
print(f"=== E3 (对_j_1) — all flagged sentences ===\n")
for sid in signatures['E3']:
    print(f"  id={sid}: {gained[sid]['text_raw'][:120]}")
print()

# E4 details
print(f"=== E4 (在_v_1) — misparse-flagged ===\n")
for sid in signatures['E4_misparse']:
    print(f"  id={sid}: {gained[sid]['text_raw'][:120]}")
print()
print(f"=== E4 (在_v_1) — correct-use (not flagged) ===\n")
for sid in signatures['E4_correct']:
    print(f"  id={sid}: {gained[sid]['text_raw'][:120]}")
print()

# Multi-hit
print(f"=== MULTIPLE SIGNATURE HITS ({len(multi_hit)} sentences) ===\n")
for sid, hits in sorted(multi_hit.items()):
    print(f"  id={sid} [{', '.join(hits)}]: {gained[sid]['text_raw'][:100]}")
print()

# R1 check
print(f"=== R1 (rbst-np-place-adp) check ===\n")
if signatures['R1']:
    print(f"  WARNING: {len(signatures['R1'])} sentences still use rbst-np-place-adp!")
else:
    print(f"  Confirmed: 0 sentences use rbst-np-place-adp (rule was removed)")

# Also verify: how many gained sentences have multi-chunk derivations (|||)?
multi_chunk = sum(1 for sid in gained if '|||' in gained[sid].get('derivation', ''))
print(f"\n  Note: {multi_chunk} gained sentences have multi-chunk derivations (|||)")

# Count how many gained sentences have non-empty derivations
has_deriv = sum(1 for sid in gained if gained[sid].get('derivation', '').strip())
print(f"  Gained sentences with non-empty derivation: {has_deriv}")
