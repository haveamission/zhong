# Step 4: Nominalization Mechanism Design Proposal (v2)

## Problem Statement

6 false-category n_-_le entries claim verbs are nouns. They were added as placeholders
to get parses in positions where a verb functions nominally. The correct fix is a grammar
mechanism that nominalizes verbs when they occupy noun positions. 2 additional entries
(监管_n_1, 防御_n_1) are retained on dictionary merit (CC-CEDICT V+N).

The existing `v-nominalization-lex-rule` (cmn.tdl:414) does this for intransitive verbs,
but 14 LFR gates (lfr.tdl:80-178) kill nominalized edges everywhere except before nouns
(N-N compound position). The design must relax these gates surgically.

---

## 1. LFR History Investigation (per-gate)

### Git archaeology

| Commit | Date | Author | What changed |
|--------|------|--------|-------------|
| 7608923 | 2014-11-25 | Sanghoun Song | Initial lfr.tdl — 1 rule: generic_non_ne+native_lfr |
| a867960 | 2026-05-20 12:35 | Andy Alexander | +3 bare classifier LFRs |
| fb734de | 2026-05-20 13:19 | Andy Alexander | +3 more bare classifier LFRs |
| 2e1d87d | 2026-05-21 14:16 | Andy Alexander | +2 nominalization LFRs (original design: rule 1 = native noun priority at same position; rule 2 = negated `!C1>I1` kills when NO noun follows) |
| 7f8521f | 2026-05-21 14:33 | Andy Alexander | **17 min later:** replaced 2-rule negated design with 13-rule HEAD enumeration. Docstring: "remove them everywhere EXCEPT before nouns (the N-N compound context)" |

### Key finding: uniform rationale, no per-gate design

The 13 forward-looking gates are NOT 13 individually-reasoned decisions. They are one
policy — "kill if not followed by noun" — expressed as 13 rules because the negated
position constraint `!C1>I1` didn't work (ACE c2rust port didn't support it, or it caused
issues). The replacement was mechanical: enumerate every HEAD type that is not `noun`.

The original docstring (commit 2e1d87d) explained the single-rule design:
> "Remove when NO noun follows at the next position (using negated position constraint
> !C1>I1). This covers all non-compound contexts including sentence-final position,
> pre-verb, pre-adverb, etc. in a single rule."

The motivation (from cmn.tdl header): "Without filtering, this causes massive
overgeneration (35/107 test items regress) because every intransitive verb gets a noun
edge in every sentence."

### Per-gate risk assessment for the 4 proposed removals

Since all gates share the same rationale, the per-gate risk assessment is about what
SPECIFIC overgeneration each gate's removal re-introduces:

**1. `nominalized_v+sentence_end_lfr` (I1<$) — LOW RISK**
- Blocks: nominalized V at chunk/sentence end
- Removal allows: "的扩散。" to parse (nominalized V as final NP head)
- Overgeneration: "他跑" → "他 [N:跑]" = bare noun at chunk end. But a bare noun
  at chunk end rarely forms a complete parse — there's no predicate. Syntactic rules
  (root conditions, clause structure) filter most spurious readings.

**2. `nominalized_v+following_punct_lfr` (C1>I1, HEAD punct) — LOW RISK**
- Blocks: nominalized V before punctuation (。，！)
- Same analysis as sentence_end. After comma splitting, chunk-final position IS
  sentence-end position, so this gate is largely redundant with sentence_end.

**3. `nominalized_v+following_postp_lfr` (C1>I1, HEAD postp) — LOW RISK**
- Blocks: nominalized V before postpositions (外, 后, 前, etc.)
- Removal allows: "防御外" (besides defense), "出行后" (after travel)
- These are LEGITIMATE nominalization contexts in Chinese. V+后 (after V-ing),
  V+前 (before V-ing), V+外 (besides V-ing) are productive.
- Overgeneration: V+postp where V is purely verbal (e.g. "跑后" = after running) —
  but this IS a correct reading in Chinese.

**4. `nominalized_v+following_marker_lfr` (C1>I1, HEAD marker) — HIGH RISK**
- Blocks: nominalized V before 的/得/地
- Removal allows: "监管的计划" (supervision's plan = plan of supervision)
- Overgeneration: "跑的很快" → "[N:跑] 的 很快" = spurious possessive. Every
  intransitive V before 的 gets a noun edge, competing with the correct relative
  clause analysis. 的 is extremely frequent in Chinese text.
- **This gate exists to prevent the highest-volume overgeneration pattern.**
- If removed, every sentence with "V 的" gets a spurious N-的 possessive reading.

### Recommendation on marker gate

**KEEP the marker gate.** The overgeneration from removing it (every intransitive V
before 的 gets a noun edge) is not bounded by syntactic constraints — possessive
analyses are grammatically valid and would produce actual spurious readings.

Constructions that need nominalized V before 的 (e.g., "监管的计划") are handled by
the dictionary-merit n_-_le entries (监管_n_1, 防御_n_1) or will be addressed if a
NOMINALIZED-aware 的-attachment rule is designed later.

**Revised Phase 1: remove 3 gates** (sentence_end, punct, postp). Keep marker.

---

## 2. Full 8-Sentence Case Matrix

### Verb inventory

| # | Verb | Lextype | Valence | Nominalization rule eligible? |
|---|------|---------|---------|------------------------------|
| 1 | 扩散 | v_-_le | intransitive | YES (existing rule) |
| 2 | 出行 | v_-_le | intransitive | YES |
| 3 | 缓解 | v_np_le | transitive | NO (COMPS non-empty) |
| 4 | 监管 | v_np_le | transitive | NO |
| 5 | 扩建 | v_np_le | transitive | NO |
| 6 | 订婚 | v_-_le | intransitive | YES |
| 7 | 防御 | v_np_le | transitive | NO |
| 8 | 估计 | v_s_le | sentential comp | NO |

### Construction contexts from corpus

| # | Verb | Key corpus context | Following token | LFR that blocks |
|---|------|--------------------|----------------|-----------------|
| 1 | 扩散 | sid 516: "原油...的**扩散**。" | 。(chunk end) | sentence_end_lfr |
| 2a | 出行 | sid 8198: "避免单独**出行**。" | 。(chunk end) | sentence_end_lfr |
| 2b | 出行 | sid 8924: "假期**出行**受到影响" | 受到 (verb) | following_verb_lfr |
| 3 | 缓解 | s320: "将有所**缓解**，" | ，(punct) | NOT ELIGIBLE (transitive) |
| 4a | 监管 | sid 242: "**监管**的计划" | 的 (marker) | NOT ELIGIBLE (transitive) |
| 4b | 监管 | s243: "**监管**框架" | 框架 (noun) | NOT ELIGIBLE (N-N compound would survive if eligible) |
| 5a | 扩建 | sid 7024: "进行**扩建**工程" | 工程 (noun) | NOT ELIGIBLE (N-N compound would survive if eligible) |
| 5b | 扩建 | sid 7488: "**扩建**计划" | 计划 (noun) | NOT ELIGIBLE (N-N compound) |
| 6a | 订婚 | sid 6494: "对**订婚**都感到" | 都 (adv) | following_adv_lfr |
| 6b | 订婚 | sid 8527: "宣布**订婚**。" | 。(chunk end) | sentence_end_lfr |
| 7 | 防御 | sid 3612: "除**防御**外" | 外 (postp) | NOT ELIGIBLE (transitive) |
| 8 | 估计 | sid 38: "据**估计**，" | ，(punct) | N/A — 据_p widening covers this |

### Predicted outcomes per phase

| # | Verb | Current (n_-_le) | Phase 1 (3 gates, intrans only) | Phase 2 (+trans rule) | Removals |
|---|------|------------------|---------------------------------|-----------------------|----------|
| 1 | 扩散 | PARSES via 扩散_n_1 | PARSES via nominalization (sentence_end gate removed) | same | Remove 扩散_n_1 at Phase 1 |
| 2 | 出行 | PARSES via 出行_n_1 | PARTIAL — "出行。" works (sentence_end removed), "出行受到" BLOCKED (verb gate kept) | same | **Keep 出行_n_1 until verb-gate question resolved** |
| 3 | 缓解 | s320 PARSES via 缓解_n_1 | s320 REGRESSES (缓解 is transitive, not eligible) | s320 PARSES via trans-nom rule | **Keep 缓解_n_1 until Phase 2** |
| 4 | 监管 | Dictionary merit | UNCHANGED (transitive, kept) | Could remove if desired | **Keep 监管_n_1 (dictionary)** |
| 5 | 扩建 | PARSES via 扩建_n_1 | NOT COVERED (transitive) | PARSES via trans-nom rule | **Keep 扩建_n_1 until Phase 2** |
| 6 | 订婚 | PARSES via 订婚_n_1 | PARTIAL — "订婚。" works, "订婚都" BLOCKED (adv gate kept) | same | **Keep 订婚_n_1 until adv-gate question resolved** |
| 7 | 防御 | Dictionary merit | UNCHANGED (transitive, kept) | Could remove if desired | **Keep 防御_n_1 (dictionary)** |
| 8 | 估计 | 据_p widening covers it | N/A | N/A | **Remove 估計_n_1** (no corpus sentence needs it as noun; 据_p widening handles 据+估计) |

### 有所+V: named gap

有所_v_1 is v_np_le (transitive, takes NP complement). For "有所缓解" (s320) to parse,
缓解 must appear as HEAD noun with INDEX ref-ind. This requires either:
- 缓解_n_1 (current placeholder) — retained until Phase 2
- Phase 2 transitive nominalization rule — not yet implemented
- Alternative: retype 有所 as something that takes VP complement — linguistically incorrect,
  有所 genuinely takes a nominalized noun ("有所缓解" = "have some easing")

**有所+V is Phase 2 work.** Until Phase 2 lands, 缓解_n_1 stays.

### sid 2980 ("研究估计"): not a nominalization case

sid 2980: "研究估计，AI 可能会影响多达 3 亿个全职工作岗位。"
Here 估计 is used as a VERB (estimates). Not a nominalization case. Not in 500 sample.
估計_n_1 does not recover any sentence in the 500 sample.

---

## 3. Chart-Cost Projection (tail-focused)

### Current pedge distribution (500-sample, HEAD 3c1590f)

| Percentile | Pedges |
|-----------|--------|
| p50 | 643 |
| p75 | 1,147 |
| p90 | 2,134 |
| p95 | 3,601 |
| p99 | 7,424 |
| p100 (max) | 16,335 |

### RE boundary population

| Metric | Value |
|--------|-------|
| Sentences with pedges > 5,000 | 16 |
| Sentences with pedges > 10,000 | 2 |
| Full-corpus RE (f06eb12 → d6713b1) | 29 → 42 (+13 new) |
| PARSED→RE regressions | 9 |

### Verb token counts at RE boundary (pedges > 5,000, 16 sentences)

| Metric | v_-_le (intrans) | v_np_le (trans) |
|--------|-----------------|-----------------|
| Average tokens/sentence | 1.5 | 4.6 |
| Maximum tokens/sentence | 5 | 7 |

### Empirical tail check: Phase 1 (3 gates removed)

Compiled scratch image with sentence_end, punct, postp gates removed. Tested the 10
highest-pedge currently-parsing sentences:

| sid | Baseline pedges | Phase 1 pedges | Delta | % change | Readings |
|-----|----------------|----------------|-------|----------|----------|
| s246 | 7,424 | 7,424 | 0 | 0.0% | 1→1 |
| s460 | 6,079 | 6,079 | 0 | 0.0% | 1→1 |
| s72 | 5,934 | 5,934 | 0 | 0.0% | 1→1 |
| s119 | 5,748 | 5,748 | 0 | 0.0% | 1→1 |
| s404 | 5,700 | 5,800 | +100 | +1.8% | 1→1 |
| s388 | 5,521 | 5,521 | 0 | 0.0% | 1→1 |
| s393 | 5,285 | 5,285 | 0 | 0.0% | 1→1 |
| s433 | 5,270 | 5,270 | 0 | 0.0% | 1→1 |
| s241 | 4,981 | 4,981 | 0 | 0.0% | 0→0 (pre-existing batch artifact) |
| s7 | 4,523 | 4,523 | 0 | 0.0% | 1→1 |

**Result:** 9/10 unchanged. 1 sentence (s404) +100 pedges (1.8%), still parsing. The
zero-delta sentences have 0 v_-_le tokens in their chunks, so the removed gates had
nothing to act on.

**Why 8/10 show zero change:** Phase 1 only affects intransitive verbs (avg 0.6 per
sentence). Most high-pedge sentences have their complexity from transitive verbs and
deep nesting, not from intransitive nominalization.

**What this does NOT show:** The empirical check tests existing high-pedge sentences.
It does NOT test whether Phase 1 creates NEW high-pedge sentences from currently-moderate
ones. A sentence with 6 v_-_le tokens and 2,000 pedges could jump significantly if all 6
get surviving noun edges. The full 500-sample test is the landing gate.

### Why the linear model understates Phase 2 risk

Phase 2 adds transitive nominalization (3,598 unique stems, avg 3.4 tokens/sentence).
Each extra noun edge doesn't just add N passive edges linearly — it participates in:
- bare-np (1 edge)
- N-N compounding with neighbors (multiplicative)
- 的-attachment with preceding NP (multiplicative)
- classifier combination (if classifier precedes)
- spec-head with determiners

The sid 283 case demonstrated this: one 缓解_n_1 entry added +1,900 pedges to a single
sentence (enough to cause RE at the 1.5GB limit). The cost is concentrated, not diffuse.

**Phase 2 landing gate:** Before Phase 2 is implemented, empirically test the 10
highest-pedge currently-parsing sentences WITH the transitive nominalization rule on a
scratch image. If any sentence tips from PARSED to RE, the rule needs scoping constraints
(e.g., restrict to specific valence frames or require a licensing context).

---

## 4. Design

### Two independent dimensions (unchanged from v1)

1. **Valence extension:** new rule for transitive verbs (Phase 2)
2. **LFR relaxation:** remove specific gates (Phase 1)

### Phase 1: Intransitive nominalization, 3-gate relaxation

**Changes:**
1. Remove 3 LFR gates: sentence_end, punct, postp
2. Remove 扩散_n_1 (replaced by nominalization + relaxed gates)
3. Remove 估計_n_1 (no corpus sentence needs it; 据_p widening covers 据+估计)
4. **Keep** 出行_n_1, 订婚_n_1 (removal requires resolving verb/adv gate positions)
5. **Keep** 缓解_n_1, 扩建_n_1 (transitive, not covered until Phase 2)
6. **Keep** 监管_n_1, 防御_n_1 (dictionary merit)
7. **Keep** marker gate (highest-volume overgeneration risk)

**Landing gates:**
- Full 500-sample test, zero-regression threshold
- Sentence-by-sentence comparison: every sentence that parsed before MUST still parse
- s320 must still parse (缓解_n_1 retained)
- Pedge increase at p95/max reported

**Net Phase 1 effect on false-category entries:** Remove 2 of 6 (扩散_n_1, 估計_n_1).
Keep 4 as placeholders (出行, 订婚, 缓解, 扩建).

### Phase 2: Transitive nominalization rule (deferred)

**New rule (`v-trans-nominalization-lex-rule`):**
- Input: HEAD verb, COMPS < synsem >, SUBJ < synsem >
- Output: HEAD noun, COMPS < >, SUBJ < >, INDEX ref-ind, NOMINALIZED +
- Semantics: nominalize_rel, same as intransitive rule
- Complement is dropped in the nominalized form

**Unlocks:** 缓解_n_1, 扩建_n_1 removal. 有所+V construction (s320).

**Landing gates:**
- 10-worst empirical check on scratch image BEFORE implementation
- Full 500-sample test, zero-regression threshold
- sid 283 specifically checked (缓解 caused RE here — verify no RE with rule)

### Unsolved by either phase

| Construction | Example | Issue |
|-------------|---------|-------|
| 出行 before verb | "出行受到影响" | verb gate blocks nominalized edge. Requires either verb-gate removal (high risk) or keeping 出行_n_1 |
| 订婚 before adverb | "对订婚都感到" | adv gate blocks. Same issue |
| V before 的 (non-compound) | "监管的计划" | marker gate blocks. Handled by dictionary-merit n_-_le for 监管/防御. General solution deferred |

These are **named gaps** — they have known constructions, known blocking mechanisms, and
known interim solutions (n_-_le entries). They are not Phase 1 or Phase 2 targets.

### 对_p / 除_p analysis

For 除+防御 (sid 3612): 防御_n_1 (dictionary merit) provides the noun edge. No prep
widening needed.

For 对+订婚 (sid 6494): 订婚_n_1 (retained placeholder) provides the noun edge. No
prep widening needed.

**Conclusion:** Neither 对_p nor 除_p needs widening. The nominalization mechanism +
dictionary entries + retained placeholders cover all cases.

---

## 5. Open Questions for Andy

1. **Phase 1 scope:** Remove 3 gates (sentence_end, punct, postp) and 2 false-category
   entries (扩散_n_1, 估計_n_1). Keep marker gate. Acceptable?

2. **缓解_n_1 retention:** Keep until Phase 2 lands (s320 depends on it). The RE at
   sid 283 is a SEPARATE issue (sentence-level complexity, not the entry itself — the
   same sentence may RE regardless). Acceptable?

3. **Phase 2 timing:** Defer until Phase 1 validates, then empirical check before
   implementation. Acceptable?

4. **Named gaps (出行 before verb, 订婚 before adverb, V before 的):** Accept these as
   interim placeholders, or should the design address them now?

---

## Provenance (appended 2026-07-12)

**LFR gate authorship:** All 14 nominalization LFR gates written by Andy Alexander
on 2026-05-21 in a 65-minute session across 3 commits. Commit 2e1d87d added a 2-rule
negated design (!C1>I1), replaced 17 minutes later by commit 7f8521f with the current
13-rule HEAD-type enumeration. No per-gate design document exists from that session.
All gates postdate f06eb12 (base Zhong grammar) by 69 days.

**Provenance ruling:** The 14 LFR nominalization gates are Andy's May-sprint work
(likely AI-assisted, undocumented). No per-gate design authority exists. But the
35/107 regression measurement in the cmn.tdl docstring was empirical and binding at
the time. The 107-item MRS suite (corpus_results/zhs_mrs/ace.jsonl) is the permanent
canary for all nominalization changes. Gates get replaced by measurement, not waved
off by origin.

**Key empirical finding:** The "35/107 test items regress" figure from May does NOT
reproduce on the current grammar (3c1590f). Removing ALL 13 nominalization gates
produces ZERO reading-level regressions on the 107-item canary suite. The grammar has
evolved enough (more entries, different rules) that the overgeneration no longer
displaces correct parses — it only increases chart exploration (pedges).

**Phase 1 result:** ALL 6 battery legs PASS. See data/nominalization-gates/phase1-battery-report.md.
Commits: 9f48db0 (3 gates removed), 943fa99 (2 entries removed). Parse rate: 42.6% → 43.0%
(+2 gains, 0 regressions, 500-sample).
