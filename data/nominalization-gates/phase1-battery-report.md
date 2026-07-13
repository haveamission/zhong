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

Measured on 213 sentences that parse on both images:

| Statistic | HEAD | Phase 1 | Delta |
|-----------|------|---------|-------|
| p50 | 685 | 685 | 0 |
| p95 | 3869 | 3869 | 0 |
| max | 7424 | 7424 | 0 |

Of 213 sentences: 183 unchanged, 22 increased, 8 decreased.
Positive increases: min +1, p50 +33, p95 +318, max +368.
Decreases from removing 2 lexical entries (fewer edges in those cells).

No tail explosion.

### Leg 6: 500-sample smoke test — PASS

| Image | Parsed | Total | Rate |
|-------|--------|-------|------|
| HEAD (3c1590f) | 213 | 500 | 42.6% |
| Phase 1 (943fa99) | 215 | 500 | 43.0% |

**Regressions: 0. Gains: 2.**

Gained sentences:
- s13: "警方 周二 表示 ， 一 名 77 岁 的 男子 ... 袭击 致死 。"
  致死 (v_-_le, intransitive) at sentence end. Gate removal allows nominalized edge to survive.
- s204: "这是 苏然 今天 第一 次 笑 。"
  笑 (v_-_le, intransitive) at sentence end. Same mechanism.

Both gains are linguistically correct nominalization uses at sentence boundaries.

## Summary

| Leg | Criterion | Result |
|-----|-----------|--------|
| 1 | 107-item MRS zero regressions | **PASS** |
| 2 | 估計/扩散 targeted validation | **PASS** |
| 3 | postp/后_sc interaction | **PASS** |
| 4 | 8-sentence case matrix | **PASS** |
| 5 | Chart metrics p50/p95/max | **PASS** |
| 6 | 500-sample smoke test | **PASS** |

**Overall: ALL 6 LEGS PASS.**

Phase 1 removes 3 LFR gates and 2 false-category entries with zero regressions
and 2 gains (+0.4% parse rate on 500-sample). Chart cost is negligible
(p50/p95/max unchanged). The nominalization mechanism is working correctly:
intransitive verbs at sentence end and before punctuation now produce noun
edges via v-nominalization-lex-rule, enabling correct parses that were
previously blocked.
