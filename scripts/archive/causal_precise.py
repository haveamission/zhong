import json, re

with open('/tmp/causal_sample.json') as f:
    sample = json.load(f)

# Parse TDL entries properly
def parse_tdl_entries(filepath):
    """Parse TDL file into dict of {surface_form: [(entry_name, type)]}."""
    entries_by_stem = {}
    with open(filepath) as f:
        content = f.read()
    
    # Split into entry blocks: each starts with "name := type"
    # and ends with "]." or "].  " or similar
    # Use a regex to find entry + its STEM
    # Pattern: entry blocks separated by blank lines or comments
    
    # Find all STEM declarations and walk backwards to find the entry name
    for m in re.finditer(r'STEM\s*<\s*"([^"]+)"\s*>', content):
        stem = m.group(1)
        # Walk backwards to find the entry name
        preceding = content[max(0, m.start()-300):m.start()]
        # The entry name is the last "name := type" before STEM
        entry_m = list(re.finditer(r'^(\S+)\s*:=\s*(\S+)', preceding, re.MULTILINE))
        if entry_m:
            last = entry_m[-1]
            ename = last.group(1)
            etype = last.group(2)
            if stem not in entries_by_stem:
                entries_by_stem[stem] = []
            entries_by_stem[stem].append((ename, etype, filepath.split('/')[-1]))
    
    return entries_by_stem

LEX_FILES = [
    '/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/cmn/zhs/lexicon-new-confident.tdl',
    '/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/cmn/zhs/lexicon-core.tdl',
    '/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/cmn/zhs/lexicon.tdl',
]

print("Parsing lexicon files...", flush=True)
all_entries = {}
for lf in LEX_FILES:
    entries = parse_tdl_entries(lf)
    for stem, elist in entries.items():
        if stem not in all_entries:
            all_entries[stem] = []
        all_entries[stem].extend(elist)

print(f"Parsed {sum(len(v) for v in all_entries.values())} entries across {len(all_entries)} stems")

# Map generic types to expected POS category
generic_to_pos = {
    'generic_common-noun': 'N',
    'generic_vv': 'V(trans)',
    'generic_va': 'A(pred)',
    'generic_jj': 'A(att)',
    'generic_name': 'PN',
    'generic_ij': 'IJ',
    'generic_pu': 'PU',
    'generic_num_ne': 'NUM',
    'generic_card': 'CARD',
    'generic_time_noun_ne': 'TN',
    'generic_year_ne': 'YR',
    'generic_temp-noun': 'TMP',
    'generic_classifier': 'CL',
    'generic_foreign-word': 'FW',
}

def type_to_pos(t):
    if 'v_s' in t or t == 'v_s_le': return 'V(s-comp)'
    if 'v_np' in t: return 'V(trans)'
    if 'v_-' in t or t == 'v_-_le': return 'V(intrans)'
    if 'v_' in t: return 'V(other)'
    if 'n_-_pn' in t or 'n_-_pr' in t: return 'PN'
    if 'n_-_h' in t: return 'N(human)'
    if 'n_-_tm' in t or 'n-opt-rel-loc' in t: return 'N(loc/tm)'
    if 'n_-' in t or t.startswith('n_'): return 'N'
    if 'a_-_pred' in t: return 'A(pred)'
    if 'a_-_att' in t: return 'A(att)'
    if 'adv' in t: return 'ADV'
    if t.startswith('p_'): return 'P'
    if 'conj' in t: return 'CONJ'
    return t

# Build the table
print("\n=== 50 SINGLE-GENERIC CASES ===\n")
print(f"{'ID':>5} | {'Chunk':40} | {'Surface':8} | {'GenericAs':10} | {'BlockingEntry':20} | {'BlockType':12} | {'BlockPOS':12}")
print("-" * 130)

single_results = []
for c in sample:
    if c['n_generics'] != 1:
        continue
    sid = c['sid']
    gtype, surface = c['generics'][0]
    gpos = generic_to_pos.get(gtype, gtype)
    chunk = c['failing_chunks'][0][:40]
    
    lex_entries = all_entries.get(surface, [])
    if lex_entries:
        for ename, etype, src in lex_entries:
            epos = type_to_pos(etype)
            print(f"{sid:>5} | {chunk:40} | {surface:8} | {gpos:10} | {ename:20} | {etype:12} | {epos:12}")
            single_results.append({
                'sid': sid, 'chunk': c['failing_chunks'][0], 'surface': surface,
                'generic': gtype, 'gpos': gpos, 'entry': ename, 'etype': etype, 'epos': epos
            })
    else:
        print(f"{sid:>5} | {chunk:40} | {surface:8} | {gpos:10} | {'NO ENTRY':20} | {'':12} | {'':12}")
        single_results.append({
            'sid': sid, 'chunk': c['failing_chunks'][0], 'surface': surface,
            'generic': gtype, 'gpos': gpos, 'entry': 'NONE', 'etype': '', 'epos': ''
        })

print("\n=== 20 MULTI-GENERIC CASES ===\n")
print(f"{'ID':>5} | {'Chunk':40} | {'Surface':8} | {'GenericAs':10} | {'BlockingEntry':20} | {'BlockType':12} | {'BlockPOS':12}")
print("-" * 130)

multi_results = []
for c in sample:
    if c['n_generics'] == 1:
        continue
    sid = c['sid']
    chunk = c['failing_chunks'][0][:40]
    
    for gtype, surface in c['generics']:
        gpos = generic_to_pos.get(gtype, gtype)
        lex_entries = all_entries.get(surface, [])
        if lex_entries:
            for ename, etype, src in lex_entries:
                epos = type_to_pos(etype)
                print(f"{sid:>5} | {chunk:40} | {surface:8} | {gpos:10} | {ename:20} | {etype:12} | {epos:12}")
                multi_results.append({
                    'sid': sid, 'chunk': c['failing_chunks'][0], 'surface': surface,
                    'generic': gtype, 'gpos': gpos, 'entry': ename, 'etype': etype, 'epos': epos
                })
        else:
            print(f"{sid:>5} | {chunk:40} | {surface:8} | {gpos:10} | {'NO ENTRY':20} | {'':12} | {'':12}")
            multi_results.append({
                'sid': sid, 'chunk': c['failing_chunks'][0], 'surface': surface,
                'generic': gtype, 'gpos': gpos, 'entry': 'NONE', 'etype': '', 'epos': ''
            })

# Summary
all_results = single_results + multi_results
has_entry = [r for r in all_results if r['entry'] != 'NONE']
no_entry = [r for r in all_results if r['entry'] == 'NONE']
pos_match = [r for r in has_entry if r['gpos'] == r['epos']]
pos_mismatch = [r for r in has_entry if r['gpos'] != r['epos']]

print(f"\n=== SUMMARY ===")
print(f"Total generic tokens in sample: {len(all_results)}")
print(f"  With explicit entry in d6713b1: {len(has_entry)}")
print(f"  Without explicit entry (no blocking): {len(no_entry)}")
print(f"  POS match (same category): {len(pos_match)}")
print(f"  POS mismatch (blocking mechanism): {len(pos_mismatch)}")

if no_entry:
    print(f"\nNO-ENTRY tokens (mechanism not lexical blocking):")
    for r in no_entry:
        print(f"  id={r['sid']}: \"{r['surface']}\" as {r['gpos']} in: {r['chunk'][:60]}")

# Save for annotation
with open('/tmp/causal_results.json', 'w') as f:
    json.dump({'single': single_results, 'multi': multi_results}, f, ensure_ascii=False, indent=2)
