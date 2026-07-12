# Deletion Ledger: f06eb12 → d6713b1

Every definition removed or type-changed in grammar files between the untouched 
grammar (f06eb12) and current HEAD (d6713b1).

## Removed Definitions

| Definition | File | Commit | Justification |
|---|---|---|---|
| `rbst-np-place-adp := np-place-adp-phrase` | rules.tdl | 87cfb9b | Rule instance for robust noun-to-locative promotion. All 12 sentences dependent on it were confirmed misparses (proper nouns, pronouns, and agents analyzed as places). Zero-dependency removal — no other rule references rbst-np-place-adp. |
| `np-place-adp-phrase := np-adp-phrase & [...]` | zhong.tdl | 87cfb9b | Type definition for the above rule. Promoted [LOC +] nouns to adjuncts via `place_p_rel`. Removed together with its only instantiation. |
| `vp3-top-coord-rule := basic-vp-top-coord-rule & apoly-top-coord-rule & [COORD-STRAT "3"]` | zhong.tdl | ab79ee2 | VP coordination strategy 3 (asyndetic/unary). Removed during CFORM/comma coordination refactor. Replaced by comma-based coordination (vp1c-top-coord, STRAT "1c"). |
| `vp3-bottom-coord-rule := unary-bottom-coord-rule & vp-bottom-coord-phrase & [COORD-STRAT "3"]` | zhong.tdl | ab79ee2 | Bottom rule for VP coordination strategy 3. Removed with its top rule. |
| (see Type Changes below) | | | |

## Type Changes (not deletions, but semantics altered)

| Definition | File | Commit | Change | Justification |
|---|---|---|---|---|
| `对方_n_1` | lexicon-core.tdl | 07b6e54 | `n_-_le` → `n_-_h_le` | Reclassified as human noun (counterpart/opponent is a person) |
| `又_c` | lexicon.tdl | 41af847 | `conj_-_le` → `conj-lex & nonque-item &` | Inlined because conj_-_le gained CFORM "1" constraint; 又 needed to remain CFORM-unconstrained |
| `conj_-_le` | zhong-letypes.tdl | 41af847 | `conj-lex & nonque-item` → `conj-lex & nonque-item & [CFORM "1"]` | Added CFORM "1" constraint. All entries still using conj_-_le (including 以及_c) are now restricted to COORD-STRAT "1" coordination rules only. |

## Added Rules (not deletions, but changes parse behavior)

| Definition | File | Commit | Effect |
|---|---|---|---|
| `0-nom-cls-nospr := bare-nominal-cls-nospr-phrase & [STYLE robust]` | rules.tdl | (May-state) | Bare nominal classifier without specifier |
| `mod-head-int-aspect := adj-head-int-aspect` | rules.tdl | 678a813 | Aspect-marking partition closure on modifiers |
| `j1-top-coord := j1-top-coord-rule & [STYLE robust]` | rules.tdl | (May-state) | Adjective coordination strategy 1 |
| `vp1c-top-coord := vp1c-top-coord-rule & [STYLE robust]` | rules.tdl | ab79ee2 | Comma-based VP coordination |
| `s1c-top-coord := s1c-top-coord-rule & [STYLE robust]` | rules.tdl | ab79ee2 | Comma-based sentence coordination |
| `n1c-top-coord := n1c-top-coord-rule & [STYLE robust]` | rules.tdl | ab79ee2 | Comma-based NP coordination |
| `n1c-mid-coord := n1c-mid-coord-rule & [STYLE robust]` | rules.tdl | ab79ee2 | Comma-based NP coordination (mid) |
| `nom-n-compound := nom-noun-compound-phrase` | rules.tdl | (May-state) | Nominalized noun compound |

## Added Types

| Definition | File | Commit | Purpose |
|---|---|---|---|
| `np-ap-comp-verb-oeq-lex` | zhong-lextypes.tdl | 7747705 | Causative AP complement verb (object equi) |
| `v_np-ap_oequi-lex` | zhong-lextypes.tdl | 7747705 | Lexical type for 使/令-class causatives |
| `appositive-dash := comma-or-colon` | zhong-lextypes.tdl | (May-state) | Em-dash treated as appositive punctuation |

## Note: conj_-_le CFORM change and 以及 coordination

The `conj_-_le` type gained `CFORM "1"` at commit 41af847. This means 以及_c (which 
still uses `conj_-_le`) is now constrained to COORD-STRAT "1" rules. On f06eb12, 
`conj_-_le` had no CFORM — 以及 could potentially participate in any coordination 
strategy. This is relevant to the open 以及 investigation: the CFORM addition may 
have narrowed 以及's coordination capability vs the untouched grammar.
