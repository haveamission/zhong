# V-Resultative Rule Proposal: Relax CHAR.LENGTH one on rslt-compound-phrase

**Date:** 2026-07-12
**Status:** PROPOSAL (approved to propose, not to land)
**Blocking:** s13 overgeneration disposition

## Correct-analysis statement

The V1+V2-result compound class (打死, 冻死, 袭击致死, 伪装成, 推迟到) is a
productive Mandarin construction where V2 expresses the result state of V1's
action. The grammar already has a full resultative compound system:
`rslt-compound-phrase` with 8 instantiated subtypes in rules.tdl (lines 264–298).

These rules work for monosyllabic V1: "张三 打 死 了 李四" parses via
`rslt-12_1-sbj` (1 reading). They fail for multi-character V1 because
`rslt-compound-phrase` constrains HEAD-DTR to `CHAR.LENGTH one` (zhong.tdl:2348).

**Existing MRS for "张三 打 死 了 李四" (rslt-12_1-sbj):**
```
_打_v_1_rel: ARG0=e2, ARG1=x(张三), ARG2=x(李四)
_死_a_1_rel: ARG0=e12, ARG1=x(张三)
ICONS: rslt(e2, e12)
```

**Intended MRS for "袋鼠 袭击 致死 了 男子" (rslt-12_1-obj):**
```
_袭击_v_1_rel: ARG0=e2, ARG1=x(袋鼠), ARG2=x(男子)
_致死_v_1_rel: ARG0=e12, ARG1=x(男子)
ICONS: rslt(e2, e12)
```
V2's result state (致死, "cause death") is predicated of V1's object (男子).
Rule: `rslt-12_1-obj` — transitive V1 + intransitive V2, object-oriented.

## Proposed change

Relax `CHAR.LENGTH one` on HEAD-DTR in `rslt-compound-phrase` (zhong.tdl:2348).

Options:
(a) Remove constraint entirely — allows any-length V1 + any-length V2
(b) Widen to `CHAR.LENGTH one-or-two` — allows mono and disyllabic V1
(c) Remove from parent, add back to specific subtypes that need it

**Recommendation: (a)** — the CHAR.LENGTH constraint was a precision heuristic
to limit overgeneration from the 8 rslt rules. With 46,378 lexical entries and
8 bidirectional combination rules, the chart cost of removing LENGTH one could be
significant. This is exactly the kind of change that needs empirical measurement
before commitment. However, it is a single-line edit in a file already under
version control.

**NOTE: This is a grammar rule change (zhong.tdl), not a lexical entry.
Requires explicit user approval per standing rules.**

## Case matrix

### Named acceptance cases

| ID | Sentence | V1 | V2 | Expected rule | Current status |
|----|----------|----|----|---------------|----------------|
| s13 | ...袋鼠 袭击 致死 。 | 袭击 (v_np_le, 2-char) | 致死 (v_-_le, 2-char) | rslt-12_1-obj | Wrong parse: nominalized 致死 as NP complement of 袭击 |
| s207 | ...伪装 成 送礼 快递员 | 伪装 (v_np_le, 2-char) | 成 (v_np_le, 1-char) | rslt-12_12 or rslt-x_12 | No parse (chunk fails) |
| s356 | ...推迟 到 明年初 | 推迟 (v_np_le, 2-char) | 到 (v_np_le, 1-char) | rslt-12_12 | No parse (chunk fails) |

**Ranking prediction for s13:** After the rule lands, both analyses exist:
(1) rslt-12_1-obj(袭击, 致死) — correct resultative
(2) head-comp(袭击, bare-np(v-nominalization(致死))) — wrong nominalized-NP

The correct analysis must be the TOP reading. If the nominalized reading tops
after the rule lands, the licensing question reopens — the nominalization mechanism
is producing a preferred wrong parse, and a constraint on nominalized-as-complement
becomes necessary.

**Note:** The ranker (MaxEnt stochastic model) was trained on an older grammar state.
If it mispreferrs the resultative, that's a ranker-staleness issue, not a grammar
issue — but distinguishing the two requires the resource-limits investigation item.

### Must-parse cases (from spot-check)

| Sentence fragment | Current status | Expected after |
|--------------------|----------------|----------------|
| 打 死 了 李四 | parses (rslt-12_1-sbj) | unchanged |
| 跑 累 了 | parses (rslt-1_1-sbj) | unchanged |

### Must-NOT-parse cases

Not every V+V is a resultative. Constraints on V2:
- V2 must be HEAD +vj (verb or adjective) — nouns, adverbs, prepositions excluded
- V2 must be LIGHT + (no filled complements)
- V2 must be lex-synsem (lexical, not phrasal)
- Both must be ASPECTED na-or-- and BARE na-or--
- V1 must be COP -, AUX -, EMPTY -

These constraints survive the LENGTH relaxation. The question is whether relaxing
LENGTH on V1 creates new false positives where a multi-character verb combines
with a following verb/adjective that happens to be in the chart but is not a
result complement. Empirical measurement required.

## Chart-cost projection

Unknown pre-measurement. The 8 rslt rules each check every pair of adjacent
lexical verb/adjective edges. Currently restricted to monosyllabic V1, which
limits the combinatorial space. Relaxing to all lengths multiplies the V1
candidate pool by the number of multi-character verbs with lexical entries.

**Must be measured empirically:** p50/p95/max on the 500-sample, plus the
10-worst-pedge sentences from the Phase 1 catalog.

## Battery specification

1. **107-item MRS suite:** zero regressions (100/107 → ≥100/107)
2. **Targeted validation:** all 3 acceptance cases parse with correct rule
3. **s13 ranking check:** resultative reading must TOP the nominalized reading
4. **Must-parse regression:** 打死, 跑累 still parse
5. **Chart metrics:** p50/p95/max on 500-sample, compared to Phase 1 baseline
6. **500-sample smoke test:** zero regressions, gains counted
7. **Every gain tree-judged:** no sampling (mechanism has demonstrated wrong-parse
   mode via the nominalization precedent — same standard applies to new rules
   until they prove otherwise)

## Scope limitations

This proposal does NOT address:
- **Potential complements (V不V2):** 找不到, 离不开. These need a separate rule
  because 不 intervenes between V and result. Not in the resultative compound family.
- **Directional complements (V+到+NP):** "推迟 到 明年初" — if rslt-12_12 fires
  for 推迟+到, the 到 consumes the complement. But "到 明年初" as a V+NP may not
  compose correctly in the resultative frame (到's complement is temporal NP, not
  V2's typical complement). Needs testing.
- **V2 character length:** The NON-HEAD-DTR already has no CHAR.LENGTH constraint,
  so V2 of any length already works (in principle). But lex-synsem requirement
  means V2 must be a bare lexical item.

## Ledger entries

**s13 status:** Live wrong parse on current HEAD. Sole reading is nominalized
misanalysis (致死 as NP object of 袭击). Tracked-wrong per interim-cost policy.
Disposition = resultative rule + ranking prediction. Must-block case #1 in
Phase 2's battery. Not a gain in verified-correct accounting.

**7-failure diagnosis reversal:** The original "3 missing lexical entries"
disposition (把, 哪, 地) shipped without the existence grep. lex-base.tdl was not
searched — only lexicon.tdl, lexicon-core.tdl, and lexicon-new-confident.tdl
were checked. The reviewer accepted the diagnosis without demanding the search
method be shown. Both misses recorded: (1) the bot searched 3 of 7 lexicon files
and reported "no entry" without disclosing the search scope; (2) the review
accepted a claimed absence without a shown search.
