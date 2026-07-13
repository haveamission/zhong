# Nominalization LFR Gate Regression Catalog

**Date:** 2026-07-12
**Grammar HEAD:** 3c1590f (feature/grammar-improvements)
**Test suite:** 107-item MRS canary (corpus_results/zhs_mrs/ace.jsonl)
**Pipeline:** yy_batch2.py (YY mode, zh_core_web_trf, --timeout 30)

## Experiment

Removed ALL 13 nominalization LFR gates from lfr.tdl (lines 80–178),
leaving only the comment block and the 7 non-nominalization rules
(generic_non_ne+native_lfr, 5 bare_cls rules, bare_cls+coexisting_num_lfr).

The 13 removed gates:
1. nominalized_v+native_noun_lfr (C1@I1 — native noun priority)
2. nominalized_v+following_verb_lfr (C1>I1)
3. nominalized_v+following_adv_lfr (C1>I1)
4. nominalized_v+following_adj_lfr (C1>I1)
5. nominalized_v+following_adp_lfr (C1>I1)
6. nominalized_v+following_det_lfr (C1>I1)
7. nominalized_v+following_num_lfr (C1>I1)
8. nominalized_v+following_cls_lfr (C1>I1)
9. nominalized_v+following_prep_lfr (C1>I1)
10. nominalized_v+following_postp_lfr (C1>I1)
11. nominalized_v+following_marker_lfr (C1>I1)
12. nominalized_v+following_conj_lfr (C1>I1)
13. nominalized_v+sentence_end_lfr (I1<$)
14. nominalized_v+following_punct_lfr (C1>I1)

(14 rules total; 13 forward/sentence-end + 1 native-noun priority = 14 LFR rules.)

## Results

| Metric | HEAD (3c1590f) | Ungated (all 13 removed) |
|--------|-----------------|--------------------------|
| Parsed | 100/107 | 101/107 |
| Failed | 7 | 6 |

### Regressions: ZERO

No sentence that parsed on HEAD lost its parse with all gates removed.

**Must-block set: EMPTY.**

The May-era docstring claim ("35/107 test items regress") does not reproduce
on the current grammar. The grammar has evolved enough (more entries, different
rules) that nominalized-edge overgeneration no longer displaces correct parses.

### Gains: 1

| ID | Sentence | HEAD readings | Ungated readings |
|----|----------|---------------|------------------|
| mrs28 | 张三 想 知道 是 哪 只 狗 哭 了 | 0 | 1 |

mrs28 gains a parse because the nominalized edge for 哭 (intransitive verb,
v_-_le) survives in a position where it was previously killed by the
following-verb gate (了 is HEAD verb). The nominalized 哭 participates in
an N-N compound or relative clause structure that enables the full parse.

### Pedge-only changes: 60 sentences

60 sentences show pedge increases with no change in reading count.
All increases — nominalized edges explore more chart cells but produce
no new complete parses.

**Distribution of positive pedge increases (60 sentences):**

| Statistic | Value |
|-----------|-------|
| min | +3 |
| median | +18 |
| mean | +44.4 |
| p95 | +101 |
| max | +847 |

**Top 10 pedge increases:**

| ID | Sentence | HEAD pedges | Ungated pedges | Delta | % |
|----|----------|-------------|----------------|-------|---|
| mrs87 | 张三 从 10 点 哭 到 3 点 | 583 | 1430 | +847 | +145% |
| mrs6 | 张三 用 一 根 香烟 跟 李四 打赌 下 过 雨 | 497 | 902 | +405 | +81% |
| mrs86 | 张三 喜欢 李四 会 哭 的 想法 | 350 | 451 | +101 | +29% |
| mrs55 | 狗 追赶 所有 会 哭 的 东西 | 464 | 559 | +95 | +20% |
| mrs96 | 那些 猫 找到 了 一种 哭 的 方法 | 359 | 454 | +95 | +26% |
| mrs33 | 那 只 被 张三 追赶 的 狗 哭 了 | 187 | 264 | +77 | +41% |
| mrs52 | 被 追赶 的 狗 哭 | 106 | 173 | +67 | +63% |
| mrs30 | 那 只 张三 追赶 的 狗 哭 了 | 119 | 177 | +58 | +49% |
| mrs57 | 狗 什么 时候 哭 的 ? | 186 | 234 | +48 | +26% |
| mrs78 | 张三 向 李四 保证 他 会 哭 | 486 | 532 | +46 | +9% |

Almost all increases involve 哭 (cry), the primary intransitive verb in the
MRS test suite. The worst case (mrs87, +847 pedges, +145%) is a sentence with
哭 between two time-point expressions — the nominalized edge creates compound
and modifier paths that all fail but cost chart exploration.

### Sentences that did NOT parse (both images)

7 sentences fail on HEAD, 6 fail on ungated (mrs28 gained):

| ID | Sentence | Status |
|----|----------|--------|
| mrs28 | 张三 想 知道 是 哪 只 狗 哭 了 | GAINED (0→1) |
| mrs49 | 张三 和 李四 互相 追赶 | fail both |
| mrs68 | 张三 在 追赶 李四 | fail both |
| mrs92 | 张三 吃 了 一 碗 的 饭 | fail both |
| mrs93 | 张三 用 了 一 把 的 刀 | fail both |
| mrs99 | 两 只 猫 躺 在 那里 | fail both |
| mrs106 | 蚊子 吃 了 张三 的 血 | fail both |

## Conclusion

Removing all 13 nominalization gates produces zero reading-level regressions
on the 107-item MRS canary suite. The cost is chart exploration overhead
(median +18 pedges, worst +847 pedges on a single sentence). The must-block
set is empty — no gate is individually required to prevent a regression.

This validates Phase 1 (remove sentence_end + punct + postp gates) as safe
with respect to the MRS canary suite. The chart cost of Phase 1 will be
strictly less than the full-ungated cost measured here.

## Reference data

- `mrs107_head_3c1590f.tsv` — HEAD image parse results
- `mrs107_ungated_all13.tsv` — ungated image parse results (all 13 gates removed)

## Provenance

All 14 nominalization LFR gates were written by Andy Alexander on 2026-05-21
in a 65-minute session across 3 commits. Commit 2e1d87d added a 2-rule negated
design (!C1>I1), replaced 17 minutes later by commit 7f8521f with the current
13-rule HEAD-type enumeration. No per-gate design document exists from that
session. The "35/107" regression figure in cmn.tdl was empirical at the time
but does not reproduce on the current grammar state (3c1590f).
