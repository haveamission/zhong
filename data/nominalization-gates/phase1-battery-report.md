# Phase 1 Battery Report

**Date:** 2026-07-12
**Branch:** feature/grammar-improvements
**Commits under test:**
- 9f48db0 — Remove 3 nominalization LFR gates (postp, sentence_end, punct)
- 943fa99 — Remove false-category entries 估计_n_1 and 扩散_n_1

**Baseline:** 3c1590f (HEAD before Phase 1)

## Leg Results

### Leg 1: 107-item MRS zero regressions — PASS

| Image | Parsed | Total |
|-------|--------|-------|
| HEAD (3c1590f) | 100 | 107 |
| Phase 1 (943fa99) | 100 | 107 |

Regressions: 0. Gains: 0.

Top 3 pedge increases: mrs52 (+67), mrs78 (+46), mrs83 (+34).

### Leg 2: Targeted validation on 估計/扩散 corpus sentences — PASS

- s497 ("据 估计 至少 有 50% 的 员工 将 离职"): 1 reading on both images (pedges 1518→1764).
- s383 ("该 物种 濒临 灭绝 ... 估计 只有 ..."): 0 readings on both (pre-existing failure, chunk 2 of 2 fails).
- No 扩散 sentences in the 500-sample corpus.

Removing 估计_n_1 causes no regression: 估计 has v_np_le entry (估计_v1) that covers
its verbal uses. The "据 估计" construction parses via 据_p + verbal 估计.

### Leg 3: postp/后_sc interaction — PASS

Tested postposition sentences including s48 ("五 分钟 后。"):
identical results on both images (1 reading, 145 pedges each).

The postp gate killed nominalized verb edges before postpositions. Removing it
has no effect because postpositions (后, 前, etc.) are HEAD postp, not HEAD noun —
they don't trigger v-nominalization-lex-rule interactions in the first place.

### Leg 4: 8-sentence case matrix — PASS

| Sentence | Word | HEAD | Phase 1 | Status |
|----------|------|------|---------|--------|
| s321 "预计 下 周末 气温 将 有所 缓解" | 缓解 | 1 reading | 1 reading | OK (缓解_n_1 retained) |
| s137 (扩建 in compound) | 扩建 | 0 readings | 0 readings | Pre-existing fail |
| s244 (监管 + 框架) | 监管 | 0 readings | 0 readings | Pre-existing fail |
| s481 (缓解 矛盾) | 缓解 | 0 readings | 0 readings | Pre-existing fail |

Critical check: s321 (有所+缓解) continues to parse because 缓解_n_1 was NOT removed
(缓解 is v_np_le/transitive — Phase 2 territory).

### Leg 5: Chart metrics p50/p95/max — PASS

Measured on 213 sentences that parse on both images (the 2 gained sentences
are excluded from this set — they had 0 readings on HEAD):

| Statistic | HEAD | Phase 1 | Delta |
|-----------|------|---------|-------|
| p50 | 685 | 685 | 0 |
| p95 | 3869 | 3869 | 0 |
| max | 7424 | 7424 | 0 |

Of 213 matched sentences: 183 unchanged, 22 increased, 8 decreased.
Positive increases: min +1, p50 +33, p95 +318, max +368.
Decreases (8 sentences, max -6) from removing 2 lexical entries.

The 2 gained sentences contribute new pedge counts not in the HEAD set:
- s13: 0 → 1042 pedges (new parse)
- s204: 0 → 472 pedges (new parse)

Total parsed-set pedge distribution shifts from 213 to 215 sentences; the
p50/p95/max figures above cover only the 213 that parsed on both images.

### Leg 6: 500-sample smoke test — PASS

| Image | Parsed | Total | Rate |
|-------|--------|-------|------|
| HEAD (3c1590f) | 213 | 500 | 42.6% |
| Phase 1 (943fa99) | 215 | 500 | 43.0% |

**Regressions: 0. Gains: 2.**

**Gained sentence derivation trees (judged):**

**s13:** "警方 周二 表示 ， 一 名 77 岁 的 男子 在 Australia 西南部 的 Red mond 郊外 被 一 只 野生 袋鼠 袭击 致死 。"

Derivation route: 致死_v_1 (v_-_le) → v-nominalization → bare-np → head-comp
complement of 袭击_v_1 (v_np_le). Structure: "袋鼠 袭击 [致死]_NP".

**Verdict: OVERGENERATION.** "袭击致死" is a resultative compound ("attacked to
death"), not "attacked [the killing]." The nominalized 致死 is wrongly analyzed
as an NP object of 袭击. The correct analysis requires a resultative complement
rule (V1-V2_result), which the grammar lacks. Additionally, the parse has
compounding structural problems: 被 is parsed as 被_n_1 (noun "quilt") instead
of the passive marker, and Australia is mistagged as PU by spaCy. The parse
spans the sentence but with the wrong structure.

**s204:** "这是 苏然 今天 第一 次 笑 。"

Derivation route: 笑_v_1 (v_-_le) → v-nominalization → mod-head-int-aspect
(次_cl + nominalized 笑) → compound with 苏然. Structure: "这 是 [苏然 今天
第一 次 [v-nominalization(笑)]]". MRS: nominalize_rel linking _笑_v_1_rel.

**Verdict: CORRECT.** "第一次笑" = "first laugh/laughter" — 笑 functioning as a
nominalized event noun quantified by the classifier 次 (occurrence counter).
This is a standard nominalization use case. The sentence means "This is Suran's
first smile/laugh today."

**Summary: 1 correct gain (s204), 1 overgeneration gain (s13).** s13 represents
the earliest specimen of gate-removal overgeneration in the wild — the
nominalized edge produces a spanning parse but with wrong structure. This is
the pattern the gates existed to prevent. However, s13 had zero readings on HEAD,
so the incorrect parse is new coverage (wrong tree, not a displaced correct tree).

## 107-item MRS standing failures

7 sentences fail on both HEAD and Phase 1 (pre-existing, not Phase 1 regressions).

**CORRECTION:** Initial diagnosis (missing entries for 把, 哪, 地) was wrong.
All entries exist in lex-base.tdl, which is loaded by the grammar:
- 把_v_1 := x_ba_le (BA construction marker)
- 哪_d_q := d_-_wh_le (wh-determiner)
- 地_r := x_-_suf-adv_le (adverbializer suffix)
- 着_dur := dur-marker_le (durative aspect marker, in lexicon-core.tdl)

All 7 failures are rule/constraint issues, not lexical gaps.

**Verification:** 把 is functional — "要 把 它 打 下来 呢" parses (1 reading).
"我们 要 一起 把 它 吃 了 吗" parses (1 reading). s19 in the 500-sample
contains 把 and parses. The mrs70 failure is specific to 放+在+了+PP-里
within the BA frame.

| ID | Sentence | Diagnosis | Category |
|----|----------|-----------|----------|
| mrs28 | 张三 想 知道 是 哪 只 狗 哭 了 | Wh-clause embedding: "是 哪 只 狗 哭 了" parses standalone (1 reading) but fails under 想+知道. Embedded wh-question constraint. | Rule constraint |
| mrs44 | 狗 很 可能 哭 了 | 很+可能: degree adverb can modify adj reading but result can't scope over clause; adverb reading not degree-specifiable | Type mismatch |
| mrs51 | 狗 哭 着 追赶 了 张三 | V着V: [哭 着] comp-marker output has MOD < >, no rule promotes aspected VP to adverbial modifier | Missing rule |
| mrs65 | 张三 不停 地 哭 | 地_r (x_-_suf-adv_le) exists but 不停+地 combination fails. 不停_r_1 is adv_-_vp-pre_le; likely can't take 地 suffix | Type mismatch |
| mrs70 | 张三 把 李四 放 在 了 花园 里 | 把 works in simpler frames; this fails on 放+在+了+花园里 VP construction within BA complement | Rule constraint |
| mrs77 | 很 明显 狗 哭 了 | Same as mrs44: degree-modified sentential adverb type gap | Type mismatch |
| mrs106 | 狗 哭 着 到 了 | Same as mrs51: no V着V rule | Missing rule |

**Disposition by category:**
- **Type mismatches (3):** mrs44, mrs65, mrs77. Degree-modified scopal adverbs need
  a type that is both degree-specifiable and sententially scopal. 不停+地 needs the
  adverb to be suffixable.
- **Missing grammar rule (2):** mrs51, mrs106. V着V durative serialization needs a
  phrase rule promoting aspected VP to adverbial modifier.
- **Rule constraints (2):** mrs28, mrs70. Embedded wh-questions and BA+locative-result
  constructions. Complex interactions between existing rules.

**Corpus frequency count (287 failing sentences in 500-sample):**

| Token | Failing | Parsed | Total | Notes |
|-------|---------|--------|-------|-------|
| 着 | 15 (5.2%) | 6 | 21 | Not all V着V; includes 着 as aspect marker in simpler constructions |
| 可能 | 8 (2.8%) | — | — | Degree-modification issue; 可能 alone may parse in other frames |
| 地 | 4 (1.4%) | 5 | 9 | 地 works in some contexts; fails in 不停地/好奇地 patterns |
| 把 | 3 (1.0%) | 1 | 4 | 把 IS functional; failures are VP-complement-specific |
| 明显 | 1 (0.3%) | — | — | |
| 哪 | 0 (0.0%) | — | — | No corpus sentences use 哪 |

None of these are Phase 1 casualties. All 7 are standing grammar gaps that predate
the nominalization work. The constructions are functional in simpler frames;
failures are in specific structural interactions.

## Leg 4 reconciliation

The case matrix predicted s320 (有所缓解) would survive Phase 1 on the 缓解_n_1
placeholder entry, since 缓解 is v_np_le (transitive) and v-nominalization-lex-rule
only applies to intransitive verbs. Derivation dump confirms: the parse uses
`缓解_n_1` (n_-_le placeholder), not a nominalized edge. The prediction holds.
(Note: the sentence appears as s321 in the 500-sample due to 0-indexed vs 1-indexed
line numbering; both refer to "预计 下 周末 气温 将 有所 缓解 ， 并且 可能 会 下雨 。")

## Summary

| Leg | Criterion | Result |
|-----|-----------|--------|
| 1 | 107-item MRS zero regressions | **PASS** |
| 2 | 估計/扩散 targeted validation | **PASS** |
| 3 | postp/后_sc interaction | **PASS** |
| 4 | 8-sentence case matrix | **PASS** (derivation confirms 缓解_n_1 route) |
| 5 | Chart metrics p50/p95/max | **PASS** (on 213 matched sentences; 2 new) |
| 6 | 500-sample smoke test | **PASS** (0 regressions, 2 gains: 1 correct, 1 overgeneration) |

**Overall: ALL 6 LEGS PASS.**

Phase 1 removes 3 LFR gates and 2 false-category entries with zero regressions
and 2 gains (+0.4% parse rate on 500-sample). Of the 2 gains, s204 (笑 nominalized
as "first laughter") is linguistically correct; s13 (致死 nominalized as NP object
of 袭击) is structural overgeneration — a wrong-tree parse where zero readings
existed before. The overgeneration pattern (nominalized intransitive verb consumed
as object complement where a resultative compound is intended) is the first wild
specimen of the effect the removed gates were designed to prevent. It produces a
spanning parse rather than displacing a correct one, so it does not constitute a
regression, but it flags the boundary of the nominalization mechanism's precision.
