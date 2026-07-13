#!/usr/bin/env python3
"""Deeper analysis: for each of 154 regressions, extract generic entries in the failing chunk."""

import json
import re
from collections import Counter, defaultdict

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

lex_with_surface_pattern = re.compile(r'\d+ (\S+) \S+ \d+ \d+ \(\\"([^\\]*)\\"')

def is_generic(name):
    return name.startswith('generic_')

# Find the 154
regressions = []
for sid in sorted(f06.keys()):
    if sid not in d67:
        continue
    f = f06[sid]
    d = d67[sid]
    if f['outcome'] == 'PARSED' and d['outcome'] == 'NO-PARSE':
        if 'rbst-np-place-adp' not in f.get('derivation', ''):
            regressions.append(sid)

# For each regression, get the generic entries specifically in failing chunks
failing_chunk_generics = Counter()  # (generic_type, surface) -> count
failing_chunk_surfaces = Counter()  # surface -> count

# Also: how many distinct generic tokens per sentence in the failing chunk?
generics_per_sentence = Counter()

for sid in regressions:
    f = f06[sid]
    d = d67[sid]
    f_chunks = f.get('chunk_detail', [])
    d_chunks = d.get('chunk_detail', [])
    deriv = f.get('derivation', '')
    chunk_derivs = deriv.split(' ||| ')

    sentence_generics = set()
    for i in range(min(len(f_chunks), len(d_chunks))):
        if f_chunks[i].get('parsed') and not d_chunks[i].get('parsed'):
            if i < len(chunk_derivs):
                entries = lex_with_surface_pattern.findall(chunk_derivs[i])
                for name, surf in entries:
                    if is_generic(name):
                        failing_chunk_generics[(name, surf)] += 1
                        failing_chunk_surfaces[surf] += 1
                        sentence_generics.add(surf)

    generics_per_sentence[len(sentence_generics)] += 1

print("=" * 80)
print("GENERIC ENTRIES IN FAILING CHUNKS ONLY")
print("=" * 80)
print(f"\nDistribution of generic token count per sentence (in failing chunks):")
for count in sorted(generics_per_sentence.keys()):
    print(f"  {count} generic tokens: {generics_per_sentence[count]} sentences")

print(f"\nUnique generic (type, surface) pairs: {len(failing_chunk_generics)}")
print(f"Unique generic surfaces: {len(failing_chunk_surfaces)}")

print(f"\nTop 50 generic surfaces in failing chunks:")
for surf, count in failing_chunk_surfaces.most_common(50):
    # Find which generic types this surface appears as
    types = [t for (t, s), c in failing_chunk_generics.items() if s == surf]
    types_str = ', '.join(sorted(set(types)))
    print(f"  {surf:20s}  {count:3d}  ({types_str})")

# Are there surfaces that appear as MULTIPLE generic types?
print(f"\nSurfaces appearing as multiple generic types:")
surface_types = defaultdict(set)
for (gtype, surf), count in failing_chunk_generics.items():
    surface_types[surf].add(gtype)
multi_type = {s: t for s, t in surface_types.items() if len(t) > 1}
for surf, types in sorted(multi_type.items()):
    print(f"  {surf:20s}  {', '.join(sorted(types))}")

# Show a few example sentences with only 1 generic in failing chunk
print(f"\nExample sentences with exactly 1 generic token in failing chunk (first 15):")
for sid in regressions:
    f = f06[sid]
    d = d67[sid]
    f_chunks = f.get('chunk_detail', [])
    d_chunks = d.get('chunk_detail', [])
    deriv = f.get('derivation', '')
    chunk_derivs = deriv.split(' ||| ')

    generics_in_failing = []
    for i in range(min(len(f_chunks), len(d_chunks))):
        if f_chunks[i].get('parsed') and not d_chunks[i].get('parsed'):
            if i < len(chunk_derivs):
                entries = lex_with_surface_pattern.findall(chunk_derivs[i])
                for name, surf in entries:
                    if is_generic(name):
                        generics_in_failing.append((name, surf))

    if len(generics_in_failing) == 1:
        gtype, gsurf = generics_in_failing[0]
        print(f"  id={sid:5d}  generic={gtype}(\"{gsurf}\")  text={f['text_raw'][:70]}")

# Count: how many unique surface forms would need explicit entries to fix all 154?
print(f"\n\nTotal unique generic surface forms across all 154 failing chunks: {len(failing_chunk_surfaces)}")
print(f"If each surface form needed one entry, that's {len(failing_chunk_surfaces)} entries to investigate.")
