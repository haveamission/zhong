#!/usr/bin/env python3
"""
Classify all 154 lexical-blocking regression sentences from Zhong grammar.
These parsed in f06eb12 (generics available) but lost parse in d6713b1 (explicit entries block generics).
"""

import json
import re
import sys
from collections import defaultdict

# --- Load data ---
f06_path = "/Users/andy/Desktop/Projects/GrammarRuleGen/data/reference-runs/results_f06eb12.jsonl"
d67_path = "/Users/andy/Desktop/Projects/GrammarRuleGen/data/reference-runs/results_d6713b1.jsonl"

lexicon_files = [
    "/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/cmn/zhs/lexicon-new-confident.tdl",
    "/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/cmn/zhs/lexicon.tdl",
    "/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/cmn/zhs/lexicon-core.tdl",
]

def load_jsonl(path):
    results = {}
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            results[rec["id"]] = rec
    return results

print("Loading results...", file=sys.stderr)
f06 = load_jsonl(f06_path)
d67 = load_jsonl(d67_path)

# --- Build lexicon lookup: surface_form -> [(entry_name, lex_type)] ---
print("Loading lexicon...", file=sys.stderr)
lexicon = defaultdict(list)

for lf in lexicon_files:
    try:
        with open(lf) as f:
            content = f.read()
    except FileNotFoundError:
        print(f"  WARNING: {lf} not found", file=sys.stderr)
        continue

    lines = content.split('\n')
    current_entry = None
    current_type = None

    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith(';'):
            continue

        header_match = re.match(r'^(\S+)\s*:=\s*(\S+)\s*&', stripped)
        if header_match:
            current_entry = header_match.group(1)
            current_type = header_match.group(2)

        header_match2 = re.match(r'^(\S+)\s*:=\s*(\S+)\s*\.\s*$', stripped)
        if header_match2 and not header_match:
            current_entry = header_match2.group(1)
            current_type = header_match2.group(2)

        stem_match = re.search(r'STEM\s*<\s*"([^"]+)"\s*>', stripped)
        if stem_match and current_entry and current_type:
            surface = stem_match.group(1)
            lexicon[surface].append((current_entry, current_type))

print(f"  Loaded {sum(len(v) for v in lexicon.values())} entries for {len(lexicon)} surface forms", file=sys.stderr)

# --- Find regression sentences ---
regressions = []
for sid in sorted(f06.keys()):
    f = f06[sid]
    d = d67.get(sid)
    if d is None:
        continue

    f_outcome = f.get("outcome", "")
    d_outcome = d.get("outcome", "")

    if f_outcome != "PARSED":
        continue
    if d_outcome == "PARSED":
        continue
    if "rbst-np-place-adp" in f.get("derivation", ""):
        continue
    if d_outcome == "RESOURCE-EXHAUSTED":
        continue

    regressions.append(sid)

print(f"Found {len(regressions)} regression sentences", file=sys.stderr)

# --- Extract generics from derivations ---
def extract_generics_from_derivation(deriv_str):
    # Use [\w-]+ to match generic_common-noun (hyphenated names)
    # Use \\?" to handle both (\" and (" quote styles in derivation strings
    matches = re.findall(r'(generic_[\w-]+) \S+ \d+ \d+ \(\\?"([^"\\]+)', deriv_str)
    # Filter out non-entry generics (generic_trait, generic_n_rel are in token features)
    matches = [(g, s) for g, s in matches if g not in ('generic_trait', 'generic_n_rel')]
    return matches

def find_lost_chunks(f_rec, d_rec):
    f_chunks = f_rec.get("chunk_detail", [])
    d_chunks = d_rec.get("chunk_detail", [])
    lost = []
    for i, fc in enumerate(f_chunks):
        if not fc.get("parsed", False):
            continue
        if i < len(d_chunks):
            dc = d_chunks[i]
            if not dc.get("parsed", False):
                lost.append((fc["chunk"], i))
        else:
            lost.append((fc["chunk"], i))
    return lost

def get_chunk_derivation(full_deriv, chunk_idx):
    if not full_deriv:
        return ""
    parts = full_deriv.split("|||")
    if chunk_idx < len(parts):
        return parts[chunk_idx].strip()
    return ""

# --- Map lex types to roles ---
def etype_to_role(etype):
    if not etype:
        return "?"
    # Verb types
    if etype in ("v_-_le",):
        return "V(intrans)"
    if etype in ("v_np_le",):
        return "V(trans)"
    if etype.startswith("v_ditrans"):
        return "V(ditrans)"
    if etype in ("v_s_le",):
        return "V(s-comp)"
    if etype in ("v_v_le",):
        return "V(v-comp)"
    if etype.startswith("v_pp") or etype.startswith("v_np-pp"):
        return "V(pp-comp)"
    if etype.startswith("v_"):
        return "V(other)"
    # Noun types
    if etype in ("n_-_le",):
        return "N"
    if etype in ("n_-_h_le",):
        return "N(human)"
    if etype in ("n_-_pn_le",):
        return "PN"
    if etype in ("n_-_l_pn_le",):
        return "N(place)"
    if etype.startswith("n-opt-rel-loc") or etype.startswith("n_tm"):
        return "N(loc/tm)"
    if etype.startswith("n_"):
        return "N(other)"
    # Adj types
    if etype in ("a_-_pred_le",):
        return "A(pred)"
    if etype in ("a_-_att_le",):
        return "A(att)"
    if etype.startswith("a_"):
        return "A(other)"
    # Adverb types
    if etype.startswith("adv_") or etype.startswith("r_"):
        return "ADV"
    # P/Conj types
    if etype.startswith("p_") or etype.startswith("conj_"):
        return "P/CONJ"
    return etype

# --- Classify each generic+explicit pair ---
def classify_one(generic_type, surface, entry_name, lex_type, chunk_text, deriv_text):
    """Classify a single generic vs explicit pair. Returns (verdict, warrant)."""
    erole = etype_to_role(lex_type)

    # =========================================================
    # (a) POS MISMATCH: generic and explicit serve different roles
    # =========================================================

    # generic_common-noun but explicit is V/A/ADV/P
    if generic_type == "generic_common-noun":
        if erole.startswith("V"):
            return ("a", f"generic_common-noun but explicit {entry_name} is {lex_type} ({erole}) -> needs n_-_le")
        if erole.startswith("A"):
            return ("a", f"generic_common-noun but explicit {entry_name} is {lex_type} ({erole}) -> needs n_-_le")
        if erole == "ADV":
            return ("a", f"generic_common-noun but explicit {entry_name} is {lex_type} (adverb) -> needs n_-_le")
        if erole.startswith("P") or erole.startswith("CONJ"):
            return ("a", f"generic_common-noun but explicit {entry_name} is {lex_type} ({erole}) -> needs n_-_le")
        if erole == "N(loc/tm)":
            return ("a", f"generic_common-noun but explicit {entry_name} is {lex_type} (loc/tm noun, more constrained) -> needs n_-_le")
        # Same N category
        return ("b", f"generic_common-noun and explicit {entry_name} is {lex_type} ({erole}) - same broad category, blocking unexpected")

    if generic_type == "generic_vv":
        if erole.startswith("A"):
            return ("a", f"generic_vv but explicit {entry_name} is {lex_type} ({erole}) -> needs verb entry")
        if erole.startswith("N"):
            return ("a", f"generic_vv but explicit {entry_name} is {lex_type} ({erole}) -> needs verb entry")
        if erole == "ADV":
            return ("a", f"generic_vv but explicit {entry_name} is {lex_type} (adverb) -> needs verb entry")
        if erole.startswith("P") or erole.startswith("CONJ"):
            return ("a", f"generic_vv but explicit {entry_name} is {lex_type} ({erole}) -> needs verb entry")

        # V(intrans) - generic was trans, explicit is intrans
        if erole == "V(intrans)":
            # Check context for complement patterns
            chunk_tokens = chunk_text.split()
            surface_idx = None
            for ti, tok in enumerate(chunk_tokens):
                if tok == surface:
                    surface_idx = ti
                    break

            needs_comp = False
            comp_desc = ""

            if surface_idx is not None:
                # Check next token
                if surface_idx + 1 < len(chunk_tokens):
                    next_tok = chunk_tokens[surface_idx + 1]
                    if next_tok in ("了", "过") and surface_idx + 2 < len(chunk_tokens):
                        next2 = chunk_tokens[surface_idx + 2]
                        if next2 in ("一", "几", "两", "三", "数"):
                            needs_comp = True
                            comp_desc = f"measure complement ({next_tok} {next2}...)"
                    elif next_tok in ("一", "几"):
                        needs_comp = True
                        comp_desc = f"measure complement ({next_tok}...)"
                    elif next_tok in ("到", "超过", "成"):
                        needs_comp = True
                        comp_desc = f"resultative/directional ({next_tok})"
                    elif next_tok == "在":
                        needs_comp = True
                        comp_desc = "V+在+LOC"
                    elif next_tok == "给":
                        needs_comp = True
                        comp_desc = "V+给"

                # Check prev token for passive
                if surface_idx >= 1:
                    prev_tok = chunk_tokens[surface_idx - 1]
                    if prev_tok == "被":
                        needs_comp = True
                        comp_desc = "passive (被+V)"

            if needs_comp:
                return ("c-fix", f"generic_vv(trans) -> explicit {entry_name} v_-_le(intrans); context: {comp_desc} -> add v_np_le")

            # Check for resultative pattern in derivation
            if "rslt-" in deriv_text:
                return ("b", f"generic_vv used in resultative; explicit {entry_name} is v_-_le -> generic allowed wrong resultative analysis")

            # Check for temporal marker complement
            if surface_idx is not None and surface_idx + 1 < len(chunk_tokens):
                next_tok = chunk_tokens[surface_idx + 1]
                if next_tok in ("后", "後", "前", "时", "時"):
                    return ("b", f"generic_vv takes temporal '{next_tok}' as complement; explicit {entry_name} is v_-_le -> misparse")

            # Default for V(trans)->V(intrans): investigate for c-fix
            return ("c-fix", f"generic_vv(trans) -> explicit {entry_name} v_-_le(intrans) -> investigate if v_np_le needed")

        # V(s-comp) - generic was trans, explicit takes sentential complement
        if erole == "V(s-comp)":
            return ("b", f"generic_vv(trans) but explicit {entry_name} is {lex_type} (s-comp) - different complement structure")

        # V(trans) - same type! The explicit entry should work the same way
        if erole == "V(trans)":
            # This is puzzling - same type shouldn't block.
            # But generic_vv is more permissive than v_np_le in some ways
            # (e.g. generic_vv may allow VP complement positions that v_np_le restricts)
            # These are typically (b) - the generic allowed a wrong parse
            return ("b", f"generic_vv and explicit {entry_name} are both V(trans) - explicit is more constrained, generic allowed wrong analysis")

        if erole in ("V(v-comp)", "V(pp-comp)", "V(ditrans)", "V(other)"):
            return ("b", f"generic_vv(trans) but explicit {entry_name} is {lex_type} ({erole}) - different complement type")

        return ("c", f"generic_vv and explicit {entry_name} is {lex_type} ({erole})")

    if generic_type == "generic_jj":
        if erole == "A(pred)":
            return ("a", f"generic_jj(att) but explicit {entry_name} is {lex_type} (pred only) -> needs a_-_att_le")
        if erole == "A(att)":
            # Same type - shouldn't block. Generic is more permissive.
            return ("b", f"generic_jj and explicit {entry_name} are both A(att) - generic allowed wrong analysis")
        if erole == "ADV":
            return ("a", f"generic_jj(att) but explicit {entry_name} is {lex_type} (adverb) -> needs a_-_att_le")
        if erole.startswith("V"):
            return ("a", f"generic_jj(att) but explicit {entry_name} is {lex_type} ({erole}) -> needs a_-_att_le")
        if erole.startswith("N"):
            return ("a", f"generic_jj(att) but explicit {entry_name} is {lex_type} ({erole}) -> needs a_-_att_le")
        return ("c", f"generic_jj and explicit {entry_name} is {lex_type} ({erole})")

    if generic_type == "generic_va":
        if erole.startswith("N"):
            return ("a", f"generic_va(pred) but explicit {entry_name} is {lex_type} ({erole}) -> needs a_-_pred_le")
        if erole == "ADV":
            return ("a", f"generic_va(pred) but explicit {entry_name} is {lex_type} (adverb) -> needs a_-_pred_le")
        if erole == "A(att)":
            return ("a", f"generic_va(pred) but explicit {entry_name} is {lex_type} (att only) -> needs a_-_pred_le")
        if erole.startswith("V"):
            return ("a", f"generic_va(pred) but explicit {entry_name} is {lex_type} ({erole}) -> needs a_-_pred_le")
        if erole == "A(pred)":
            # Same type - generic is more permissive (spr-head-noncl etc)
            if "spr-head-noncl" in deriv_text:
                return ("b", f"generic_va used in spr-head-noncl; explicit {entry_name} is also A(pred) -> misparse with wrong specifier")
            return ("b", f"generic_va and explicit {entry_name} are both A(pred) - generic allowed wrong analysis")
        return ("c", f"generic_va and explicit {entry_name} is {lex_type} ({erole})")

    if generic_type == "generic_name":
        if erole in ("PN", "N(place)"):
            return ("b", f"generic_name and explicit {entry_name} is {lex_type} ({erole}) - same category, generic more permissive")
        return ("a", f"generic_name but explicit {entry_name} is {lex_type} ({erole}) -> needs proper noun entry")

    if generic_type == "generic_ij":
        # IJ is very loose
        if erole == "A(pred)":
            return ("b", f"generic_ij used loosely; explicit {entry_name} is {lex_type} (A-pred) -> generic-luck")
        if erole == "ADV":
            return ("b", f"generic_ij used loosely; explicit {entry_name} is {lex_type} (adverb) -> generic-luck")
        if erole.startswith("A"):
            return ("b", f"generic_ij used loosely; explicit {entry_name} is {lex_type} ({erole}) -> generic-luck")
        return ("c", f"generic_ij and explicit {entry_name} is {lex_type} ({erole})")

    # Fallback for other generic types
    return ("c", f"{generic_type} and explicit {entry_name} is {lex_type} ({erole})")


def classify_generic(generic_type, surface, explicit_entries, chunk_text, deriv_text):
    """
    Classify a blocked generic entry against all its explicit entries.
    Returns (verdict, warrant, entry_name, lex_type).
    """
    if not explicit_entries:
        return ("c", f"no explicit entry found for '{surface}' - collateral (another blocked generic caused chunk failure)", "NONE", "")

    verdicts = []
    for entry_name, lex_type in explicit_entries:
        v, w = classify_one(generic_type, surface, entry_name, lex_type, chunk_text, deriv_text)
        verdicts.append((v, w, entry_name, lex_type))

    # Priority: (a) > (c-fix) > (b) > (c)
    priority = {"a": 0, "c-fix": 1, "b": 2, "c": 3}
    verdicts.sort(key=lambda x: priority.get(x[0], 99))
    return verdicts[0]


# --- Process all regressions ---
results = []

for sid in regressions:
    f_rec = f06[sid]
    d_rec = d67[sid]

    lost_chunks = find_lost_chunks(f_rec, d_rec)

    if not lost_chunks:
        results.append({
            "sid": sid, "chunk_text": "", "surface": "", "generic_type": "",
            "explicit_entry": "", "explicit_type": "", "verdict": "c",
            "warrant": "no lost chunks identified"
        })
        continue

    for chunk_text, chunk_idx in lost_chunks:
        chunk_deriv = get_chunk_derivation(f_rec.get("derivation", ""), chunk_idx)
        generics = extract_generics_from_derivation(chunk_deriv)

        if not generics:
            results.append({
                "sid": sid, "chunk_text": chunk_text, "surface": "", "generic_type": "",
                "explicit_entry": "", "explicit_type": "", "verdict": "c",
                "warrant": "chunk lost parse but no generics in f06 derivation - collateral or derivation extraction issue"
            })
            continue

        for generic_type, surface in generics:
            if generic_type in ("generic_num_ne",):
                continue

            explicit = lexicon.get(surface, [])
            verdict, warrant, entry_name, lex_type = classify_generic(
                generic_type, surface, explicit, chunk_text, chunk_deriv
            )

            results.append({
                "sid": sid, "chunk_text": chunk_text, "surface": surface,
                "generic_type": generic_type, "explicit_entry": entry_name,
                "explicit_type": lex_type, "verdict": verdict, "warrant": warrant
            })

# --- Write TSV output ---
outpath = "/tmp/regression_sweep.tsv"
with open(outpath, "w") as f:
    f.write("sid\tchunk_text\tsurface\tgeneric_type\texplicit_entry\texplicit_type\tverdict\twarrant\n")
    for r in results:
        f.write("\t".join(str(r[k]) for k in ["sid","chunk_text","surface","generic_type","explicit_entry","explicit_type","verdict","warrant"]) + "\n")

print(f"\nWrote {len(results)} rows to {outpath}", file=sys.stderr)

# --- Summary ---
verdict_counts = defaultdict(int)
sentence_verdicts = defaultdict(set)

for r in results:
    v = r["verdict"]
    verdict_counts[v] += 1
    sentence_verdicts[r["sid"]].add(v)

# Per-sentence: if ANY token is (a), the sentence is fixable
# Mixed (b+c) = collateral c tokens alongside blocked b tokens -> classify as (b)
sentence_class = defaultdict(int)
for sid, vset in sentence_verdicts.items():
    if "a" in vset:
        sentence_class["a (POS mismatch - fixable)"] += 1
    elif "c-fix" in vset:
        sentence_class["c-fix (complement type needed)"] += 1
    elif "b" in vset:
        # b alone, or b+c (c are collateral) -> correct loss
        sentence_class["b (generic-luck - correct loss)"] += 1
    elif vset <= {"c"}:
        sentence_class["c (undetermined)"] += 1
    else:
        sentence_class["mixed (other)"] += 1

print("\n=== SUMMARY ===", file=sys.stderr)
print(f"\nTotal regression sentences: {len(regressions)}", file=sys.stderr)
print(f"Total rows (token-level): {len(results)}", file=sys.stderr)

print(f"\nToken-level verdict counts:", file=sys.stderr)
for v in sorted(verdict_counts.keys()):
    print(f"  {v}: {verdict_counts[v]}", file=sys.stderr)

print(f"\nSentence-level classification:", file=sys.stderr)
for cls in sorted(sentence_class.keys()):
    print(f"  {cls}: {sentence_class[cls]}", file=sys.stderr)

# Write detailed summary
summary_path = "/tmp/regression_sweep_summary.txt"
with open(summary_path, "w") as f:
    f.write(f"Total regression sentences: {len(regressions)}\n")
    f.write(f"Total rows (token-level): {len(results)}\n")
    f.write(f"\nToken-level verdict counts:\n")
    for v in sorted(verdict_counts.keys()):
        f.write(f"  {v}: {verdict_counts[v]}\n")
    f.write(f"\nSentence-level classification:\n")
    for cls in sorted(sentence_class.keys()):
        f.write(f"  {cls}: {sentence_class[cls]}\n")

    f.write(f"\n\n{'='*60}\n(a) POS MISMATCH - fixable via dual-category entry\n{'='*60}\n")
    a_sids = sorted([sid for sid, vset in sentence_verdicts.items() if "a" in vset])
    for sid in a_sids:
        rows = [r for r in results if r["sid"] == sid and r["verdict"] == "a"]
        for r in rows:
            f.write(f"  sid={r['sid']} surface='{r['surface']}' {r['generic_type']} -> {r['explicit_entry']}({r['explicit_type']})\n")
            f.write(f"    chunk: {r['chunk_text']}\n")
            f.write(f"    {r['warrant']}\n\n")

    f.write(f"\n{'='*60}\n(c-fix) COMPLEMENT TYPE NEEDED\n{'='*60}\n")
    cfix_sids = sorted([sid for sid, vset in sentence_verdicts.items() if "c-fix" in vset and "a" not in vset])
    for sid in cfix_sids:
        rows = [r for r in results if r["sid"] == sid and r["verdict"] == "c-fix"]
        for r in rows:
            f.write(f"  sid={r['sid']} surface='{r['surface']}' {r['generic_type']} -> {r['explicit_entry']}({r['explicit_type']})\n")
            f.write(f"    chunk: {r['chunk_text']}\n")
            f.write(f"    {r['warrant']}\n\n")

    f.write(f"\n{'='*60}\n(b) GENERIC-LUCK - correct loss\n{'='*60}\n")
    b_sids = sorted([sid for sid, vset in sentence_verdicts.items() if vset <= {"b"}])
    for sid in b_sids:
        rows = [r for r in results if r["sid"] == sid and r["verdict"] == "b"]
        for r in rows:
            f.write(f"  sid={r['sid']} surface='{r['surface']}' {r['generic_type']} -> {r['explicit_entry']}({r['explicit_type']})\n")
            f.write(f"    chunk: {r['chunk_text']}\n")
            f.write(f"    {r['warrant']}\n\n")

    f.write(f"\n{'='*60}\n(c) UNDETERMINED\n{'='*60}\n")
    c_sids = sorted([sid for sid, vset in sentence_verdicts.items() if vset <= {"c"}])
    for sid in c_sids:
        rows = [r for r in results if r["sid"] == sid]
        for r in rows:
            f.write(f"  sid={r['sid']} surface='{r['surface']}' {r['generic_type']} -> {r['explicit_entry']}({r['explicit_type']})\n")
            f.write(f"    chunk: {r['chunk_text']}\n")
            f.write(f"    {r['warrant']}\n\n")

print(f"Summary written to {summary_path}", file=sys.stderr)
