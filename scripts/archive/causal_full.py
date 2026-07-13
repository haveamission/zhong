import json, re

with open('/tmp/causal_sample.json') as f:
    sample = json.load(f)

# Lexicon entries for each surface form
LEX_FILE = '/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/cmn/zhs/lexicon-new-confident.tdl'
LEX_CORE = '/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/cmn/zhs/lexicon-core.tdl'
LEX_MAIN = '/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/cmn/zhs/lexicon.tdl'

def find_all_entries(surface):
    """Find all lexical entries for a surface form across all lexicon files."""
    results = []
    for filepath in [LEX_FILE, LEX_CORE, LEX_MAIN]:
        with open(filepath) as f:
            content = f.read()
        for m in re.finditer(r'^(\S+)\s*:=\s*(\S+)', content, re.MULTILINE):
            ename = m.group(1)
            etype = m.group(2)
            # Check if this entry has STEM < "surface" >
            # Get the full entry block (up to next entry or EOF)
            start = m.start()
            # Find the STEM within a reasonable range
            block = content[start:start+500]
            if f'"{surface}"' in block and 'STEM' in block:
                src = filepath.split('/')[-1]
                results.append((ename, etype, src))
    return results

# Map generic types to their implied POS
generic_pos = {
    'generic_common-noun': 'NOUN',
    'generic_vv': 'TRANS-VERB', 
    'generic_va': 'PRED-ADJ',
    'generic_jj': 'ATT-ADJ',
    'generic_name': 'PROPER-NOUN',
    'generic_ij': 'INTERJ',
    'generic_pu': 'PUNCT',
    'generic_num_ne': 'NUMBER',
    'generic_card': 'CARDINAL',
    'generic_time_noun_ne': 'TIME-NOUN',
    'generic_year_ne': 'YEAR',
    'generic_temp-noun': 'TEMP-NOUN',
}

# Map explicit types to their implied POS
def classify_type(etype):
    if etype.startswith('v_s'): return 'S-COMP-VERB'
    if etype.startswith('v_np'): return 'TRANS-VERB'
    if etype.startswith('v_-'): return 'INTRANS-VERB'
    if etype.startswith('v_'): return 'VERB'
    if etype.startswith('n_-_pn'): return 'PROPER-NOUN'
    if 'n_-' in etype or 'n-' in etype: return 'NOUN'
    if 'a_-_pred' in etype: return 'PRED-ADJ'
    if 'a_-_att' in etype: return 'ATT-ADJ'
    if etype.startswith('adv'): return 'ADVERB'
    if etype.startswith('p_'): return 'PREPOSITION'
    if etype.startswith('conj'): return 'CONJUNCTION'
    return etype

print("=== CAUSAL VALIDATION TABLE ===")
print(f"{'ID':>5} | {'Surface':8} | {'Generic Type':22} | {'Blocking Entry':25} | {'Entry Type':20} | {'Type Class':15} | {'Mismatch':10}")
print("-" * 120)

for c in sample:
    sid = c['sid']
    is_single = c['n_generics'] == 1
    
    for gtype, surface in c['generics']:
        entries = find_all_entries(surface)
        gpos = generic_pos.get(gtype, gtype)
        
        if entries:
            for ename, etype, src in entries:
                eclass = classify_type(etype)
                mismatch = gpos != eclass
                # For verb subtypes, check if generic_vv (trans) vs v_-_le (intrans)
                if gtype == 'generic_vv' and 'VERB' in eclass:
                    mismatch_detail = 'VERB-SUBTYPE' if eclass != 'TRANS-VERB' else 'SAME'
                elif gtype == 'generic_common-noun' and 'NOUN' in eclass:
                    mismatch_detail = 'SAME'
                elif gtype == 'generic_jj' and 'ADJ' in eclass:
                    mismatch_detail = 'ADJ-SUBTYPE' if eclass != 'ATT-ADJ' else 'SAME'
                elif gtype == 'generic_va' and 'ADJ' in eclass:
                    mismatch_detail = 'SAME-ISH'
                else:
                    mismatch_detail = 'POS-MISMATCH' if mismatch else 'SAME'
                
                tag = 'SINGLE' if is_single else 'MULTI'
                print(f"{sid:>5} | {surface:8} | {gtype:22} | {ename:25} | {etype:20} | {eclass:15} | {mismatch_detail}")
        else:
            print(f"{sid:>5} | {surface:8} | {gtype:22} | {'NO ENTRY':25} | {'':20} | {'':15} | NO-BLOCK")
