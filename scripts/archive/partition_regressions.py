#!/usr/bin/env python3
"""Partition 154 non-rbst regressions into lexical-blocking vs constraint-caused vs residue."""

import json
import re
from collections import Counter, defaultdict

# Load both result files
def load_results(path):
    results = {}
    with open(path) as f:
        for line in f:
            if line.strip():
                rec = json.loads(line)
                results[rec['id']] = rec
    return results

f06 = load_results('/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/data/reference-runs/results_f06eb12.jsonl')
d67 = load_results('/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/data/reference-runs/results_d6713b1.jsonl')

# Find the 154 non-rbst regressions
regressions = []
for sid in sorted(f06.keys()):
    if sid not in d67:
        continue
    f = f06[sid]
    d = d67[sid]
    if f['outcome'] == 'PARSED' and d['outcome'] == 'NO-PARSE':
        if 'rbst-np-place-adp' not in f.get('derivation', ''):
            regressions.append(sid)

print(f"Total non-rbst regressions found: {len(regressions)}")
print()

# Regex to extract lexical entries from derivation
# Pattern: NUMBER ENTRY_NAME SCORE FROM TO ("surface_form")
lex_entry_pattern = re.compile(r'\d+ (\S+) \S+ \d+ \d+ \("')
# More precise pattern to also capture surface form
lex_with_surface_pattern = re.compile(r'\d+ (\S+) \S+ \d+ \d+ \(\\"([^\\]*)\\"')

def extract_lex_entries(derivation):
    """Extract all lexical entry names from a derivation string."""
    return lex_entry_pattern.findall(derivation)

def extract_lex_entries_with_surface(derivation):
    """Extract (entry_name, surface_form) pairs from a derivation string."""
    return lex_with_surface_pattern.findall(derivation)

def is_generic(entry_name):
    return entry_name.startswith('generic_')

# Partition
generic_candidates = []  # lexical-blocking candidates
constraint_candidates = []  # constraint-caused candidates

# Track generic surface forms
all_generic_surfaces = Counter()
# Track which generic types appear
all_generic_types = Counter()

# For chunk-level analysis
chunk_level_details = []

for sid in regressions:
    f = f06[sid]
    deriv = f.get('derivation', '')

    entries = extract_lex_entries(deriv)
    entries_with_surface = extract_lex_entries_with_surface(deriv)

    generic_entries = [(name, surf) for name, surf in entries_with_surface if is_generic(name)]

    if generic_entries:
        generic_candidates.append(sid)
        for name, surf in generic_entries:
            all_generic_surfaces[surf] += 1
            all_generic_types[name] += 1
    else:
        constraint_candidates.append(sid)

print("=" * 80)
print("PARTITION SUMMARY")
print("=" * 80)
print(f"Lexical-blocking CANDIDATES (f06 derivation has generic entries): {len(generic_candidates)}")
print(f"Constraint-caused CANDIDATES (f06 derivation has NO generic entries): {len(constraint_candidates)}")
print(f"Total: {len(generic_candidates) + len(constraint_candidates)}")
print()

# For generic candidates: which chunk(s) failed?
print("=" * 80)
print("CHUNK-LEVEL ANALYSIS FOR GENERIC CANDIDATES")
print("=" * 80)

generic_in_failing_chunk = 0
generic_not_in_failing_chunk = 0
ambiguous_chunk = 0

for sid in generic_candidates:
    f = f06[sid]
    d = d67[sid]

    f_chunks = f.get('chunk_detail', [])
    d_chunks = d.get('chunk_detail', [])

    deriv = f.get('derivation', '')

    # Split derivation by " ||| " to get per-chunk derivations
    chunk_derivs = deriv.split(' ||| ')

    # Find which chunks failed (parsed in f06 but not in d67)
    failing_chunk_indices = []
    for i in range(min(len(f_chunks), len(d_chunks))):
        if f_chunks[i].get('parsed') and not d_chunks[i].get('parsed'):
            failing_chunk_indices.append(i)

    # Check if generic entries appear in the failing chunk derivations
    if not failing_chunk_indices:
        # Weird case: no chunk-level regression found (maybe different chunking)
        ambiguous_chunk += 1
        continue

    found_generic_in_failing = False
    for idx in failing_chunk_indices:
        if idx < len(chunk_derivs):
            chunk_deriv = chunk_derivs[idx]
            chunk_generics = [(name, surf) for name, surf in
                            lex_with_surface_pattern.findall(chunk_deriv) if is_generic(name)]
            if chunk_generics:
                found_generic_in_failing = True
                break

    if found_generic_in_failing:
        generic_in_failing_chunk += 1
    else:
        generic_not_in_failing_chunk += 1

print(f"Generic entry appears in FAILING chunk: {generic_in_failing_chunk}")
print(f"Generic entry appears only in PASSING chunks: {generic_not_in_failing_chunk}")
print(f"Ambiguous (no clear chunk-level regression): {ambiguous_chunk}")
print()

print("=" * 80)
print("MOST COMMON GENERIC SURFACE FORMS (top 40)")
print("=" * 80)
for surf, count in all_generic_surfaces.most_common(40):
    print(f"  {surf:20s}  {count:3d} occurrences")
print()

print("=" * 80)
print("GENERIC ENTRY TYPES DISTRIBUTION")
print("=" * 80)
for name, count in all_generic_types.most_common():
    print(f"  {name:30s}  {count:3d} occurrences")
print()

print("=" * 80)
print("CONSTRAINT-CAUSED CANDIDATES (first 20)")
print("=" * 80)
for i, sid in enumerate(constraint_candidates[:20]):
    f = f06[sid]
    text = f['text_raw'][:80]
    print(f"  id={sid:5d}  {text}")
print()

# Deeper analysis of constraint-caused: what changed between runs?
print("=" * 80)
print("CONSTRAINT-CAUSED: CHUNK DETAIL")
print("=" * 80)
for sid in constraint_candidates[:20]:
    f = f06[sid]
    d = d67[sid]
    f_chunks = f.get('chunk_detail', [])
    d_chunks = d.get('chunk_detail', [])

    print(f"\n  id={sid}: {f['text_raw'][:60]}")
    for i in range(max(len(f_chunks), len(d_chunks))):
        f_parsed = f_chunks[i].get('parsed') if i < len(f_chunks) else 'N/A'
        d_parsed = d_chunks[i].get('parsed') if i < len(d_chunks) else 'N/A'
        chunk_text = f_chunks[i].get('chunk', '')[:50] if i < len(f_chunks) else '?'
        if f_parsed != d_parsed:
            print(f"    chunk {i}: f06={f_parsed} d67={d_parsed}  {chunk_text}")

# For constraint-caused, extract ALL lexical entries to see what entries are used
print()
print("=" * 80)
print("CONSTRAINT-CAUSED: LEXICAL ENTRIES IN FAILING CHUNKS (first 20)")
print("=" * 80)
constraint_entries_in_failing = Counter()
for sid in constraint_candidates:
    f = f06[sid]
    d = d67[sid]
    f_chunks = f.get('chunk_detail', [])
    d_chunks = d.get('chunk_detail', [])

    deriv = f.get('derivation', '')
    chunk_derivs = deriv.split(' ||| ')

    failing_chunk_indices = []
    for i in range(min(len(f_chunks), len(d_chunks))):
        if f_chunks[i].get('parsed') and not d_chunks[i].get('parsed'):
            failing_chunk_indices.append(i)

    for idx in failing_chunk_indices:
        if idx < len(chunk_derivs):
            entries = extract_lex_entries_with_surface(chunk_derivs[idx])
            for name, surf in entries:
                constraint_entries_in_failing[f"{name} (\"{surf}\")"] += 1

print("Most common entries in failing chunks of constraint-caused sentences:")
for entry, count in constraint_entries_in_failing.most_common(30):
    print(f"  {entry:50s}  {count:3d}")

# Check: are there entries in d67 that don't exist in f06 that could be blocking?
# Look at what new lexical entries might have been added
print()
print("=" * 80)
print("ALL CONSTRAINT-CAUSED SENTENCE IDS")
print("=" * 80)
print(f"Total: {len(constraint_candidates)}")
for sid in constraint_candidates:
    f = f06[sid]
    print(f"  id={sid:5d}  {f['text_raw'][:80]}")

# Summary of generic candidates with the generic entry only in passing chunks
print()
print("=" * 80)
print("GENERIC-IN-PASSING-CHUNKS-ONLY (generic not in failing chunk)")
print("=" * 80)
print(f"Count: {generic_not_in_failing_chunk}")
# These are effectively constraint-caused too
for sid in generic_candidates:
    f = f06[sid]
    d = d67[sid]
    f_chunks = f.get('chunk_detail', [])
    d_chunks = d.get('chunk_detail', [])
    deriv = f.get('derivation', '')
    chunk_derivs = deriv.split(' ||| ')

    failing_chunk_indices = []
    for i in range(min(len(f_chunks), len(d_chunks))):
        if f_chunks[i].get('parsed') and not d_chunks[i].get('parsed'):
            failing_chunk_indices.append(i)

    if not failing_chunk_indices:
        continue

    found_generic_in_failing = False
    for idx in failing_chunk_indices:
        if idx < len(chunk_derivs):
            chunk_generics = [name for name, surf in
                            lex_with_surface_pattern.findall(chunk_derivs[idx]) if is_generic(name)]
            if chunk_generics:
                found_generic_in_failing = True
                break

    if not found_generic_in_failing:
        # Show the generic entries and which chunk they're in
        for ci, cd in enumerate(chunk_derivs):
            generics = [(name, surf) for name, surf in
                       lex_with_surface_pattern.findall(cd) if is_generic(name)]
            if generics:
                f_parsed = f_chunks[ci].get('parsed', '?') if ci < len(f_chunks) else '?'
                d_parsed = d_chunks[ci].get('parsed', '?') if ci < len(d_chunks) else '?'
                print(f"  id={sid}: chunk {ci} (f06={f_parsed}, d67={d_parsed}): {generics}")

# Final refined partition
print()
print("=" * 80)
print("REFINED PARTITION")
print("=" * 80)
print(f"Lexical-blocking (generic in failing chunk):     {generic_in_failing_chunk}")
print(f"Constraint-caused (no generics at all):          {len(constraint_candidates)}")
print(f"Residue - generic only in passing chunk:         {generic_not_in_failing_chunk}")
print(f"Residue - ambiguous chunk mapping:               {ambiguous_chunk}")
print(f"Total:                                           {generic_in_failing_chunk + len(constraint_candidates) + generic_not_in_failing_chunk + ambiguous_chunk}")
