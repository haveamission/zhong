# Pre-Registered Misparse Signatures

Written BEFORE reference run results are available. These signatures will be 
swept mechanically across both datasets. Additions after the data lands require 
explicit justification and are marked as post-hoc.

## Derivation-Rule Signatures (match in rule-name position of derivation tree)

| ID | Pattern | What it detects | Source |
|---|---|---|---|
| R1 | `rbst-np-place-adp` | Robust noun→locative promotion. Every instance in our 500-sample was a misparse (proper nouns, agents, pronouns as places). | Confirmed across 12 sentences at f06eb12 (SESSION_LOG) |

## Derivation-Entry Signatures (match in lexical-entry-name position)

| ID | Pattern | What it detects | Misparse confirmed | Correct-use contexts |
|---|---|---|---|---|
| E1 | `和_p` | 和 as comitative preposition (takes VP complement). In coordination contexts this is always wrong — should be 和_c (conjunction). | 6/6 in gains sweep | 0/15 in random sample of parsed sentences |
| E2 | `对_ij` | 对 as interjection/discourse marker mid-sentence. When appearing before NP+VP, always wrong — should be 对_p (preposition). | 3/3 in gains sweep | 0/16 in full 对-sentence audit (discourse uses parse via 对_v_1 instead) |
| E3 | `对_j_1` | 对 as predicative adjective "correct". When appearing before NP in PP-like position, wrong — should be 对_p. | 1/1 in gains sweep | 0/16 in full audit |
| E4 | `在_v_1` where context is prepositional | 在 as verb where the correct analysis is preposition (在_p_2). CAUTION: 在_v_1 has legitimate uses (existential, copular, V+在+LOC resultative). | 3/8 flagged in gains sweep | 5/8 were correct (existential/copular/V+在) |

## Context Rules for E4 (在_v_1 disambiguation)

在_v_1 is a MISPARSE when:
- Followed by time-NP + VP ("在 周五 反弹" = "on Friday rebounded") 
- In "尤其是 在 X" fragments (adverbial "especially in X")
- In "并 在 X 时" temporal subordinate clauses

在_v_1 is CORRECT when:
- V+在+LOC pattern: verb precedes 在 ("发表 在", "落 在", "住 在")
- Copular/existential: subject + 在 + location ("太阳 在 后面", "就 在 这时")
- Classical Chinese existential ("只 在 此 山 中")

Automated disambiguation: check if 在 is preceded by another verb in the same 
chunk. If yes → likely correct (V+在 resultative). If 在 is chunk-initial or 
follows adverb/subject → likely prepositional misparse.

## Generic-Entry Signatures (supplementary — not misparse per se)

| ID | Pattern | What it indicates |
|---|---|---|
| G1 | `generic_vv` | Token parsed via generic transitive verb. May indicate missing lexical entry. Not inherently wrong — grammar licenses this as fallback. |
| G2 | `generic_common-noun` | Token parsed via generic count noun (NN tag). |
| G3 | `generic_jj` | Token parsed via generic attributive adjective (JJ tag). |

Generic entries are not misparses but are candidates for lexical gap identification.
Their count per sentence indicates how much of the parse depends on fallback 
vs explicit entries.

## Sweep Procedure

For each sentence in the reference dataset with outcome=PARSED:
1. Extract all lexical entry names from derivation: `re.findall(r'\d+ (\S+) \S+ \d+ \d+ \("', deriv)`
2. Extract all rule names: `re.findall(r'\(\d+ (\S+) \S+ \d+ \d+ \(', deriv)`
3. Match against signatures R1, E1-E4, G1-G3
4. For E4: apply context rules (check preceding token in chunk)
5. Classify: SIGNATURE-FLAGGED (potential misparse) vs CLEAN (no known signature)

## What the sweep CANNOT detect

- Novel misparse families not yet identified (unknown unknowns)
- Type B misparses where the wrong entry happens to not be in our signature list
- Correct-looking derivations with wrong semantic interpretation (MRS errors)
- Sentences that parse but shouldn't (overgeneration with no structural signal)

The 77 CLEAN sentences from the gains audit had a 2/12 misparse rate on random 
sampling (the 对 family was discovered this way). The full corpus will have an 
unknown proportion of unflagged misparses. The signature sweep is a lower bound 
on incorrectness, not an upper bound.
