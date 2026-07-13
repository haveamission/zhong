# V-Resultative Rule Proposal: Relax CHAR.LENGTH one on rslt-compound-phrase

**Date:** 2026-07-12 (amended 2026-07-13)
**Status:** PROPOSAL (approved to propose, not to land) — AMENDMENT v2
**Blocking:** s13 overgeneration disposition

## Correct-analysis statement

The V1+V2-result compound class (打死, 冻死, 袭击致死, 伪装成, 推迟到) is a
productive Mandarin construction where V2 expresses the result state of V1's
action. The grammar already has a full resultative compound system:
`rslt-compound-phrase` with 8 instantiated subtypes in rules.tdl (lines 264–298).

These rules work for monosyllabic V1: "张三 打 死 了 李四" parses via
`rslt-12_1-sbj` (1 reading) **in plain-text mode**. They fail for multi-character
V1 because `rslt-compound-phrase` constrains HEAD-DTR to `CHAR.LENGTH one`
(zhong.tdl:2348).

**Existing MRS for "张三 打 死 了 李四" (rslt-12_1-sbj, plain-text mode):**
```
_打_v_1_rel: ARG0=e2, ARG1=x(张三), ARG2=x(李四)
_累_a_1_rel: ARG0=e12, ARG1=x(张三)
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

## Two-construction split

The original count of 5 sentences conflated two distinct constructions.

### Construction A: Plain V1+V2 resultative (3 sentences)

Adjacent V1+V2 where V2 is a result complement. spaCy tokenizes V1 and V2 as
separate tokens. CHAR.LENGTH one on V1 is the sole blocker.

| ID | Sentence fragment | V1 | V2 | spaCy tokenization | Blocked by |
|----|-------------------|----|----|--------------------|-----------| 
| s13 | 袭击 致死 | 袭击 (2-char) | 致死 (2-char) | 袭击/致死 (2 tokens) | CHAR.LENGTH one on V1 |
| s207 | 伪装 成 | 伪装 (2-char) | 成 (1-char) | 伪装/成 (2 tokens) | CHAR.LENGTH one on V1 |
| s356 | 推迟 到 | 推迟 (2-char) | 到 (1-char) | 推迟/到 (2 tokens) | CHAR.LENGTH one on V1 |

### Construction B: V不V2 potential complement (2 sentences)

Three-morpheme construction with negation infix 不. spaCy tokenizes as **three
separate tokens** (V/不/V2). This is a DIFFERENT construction from plain
resultatives — it tests whether the result CAN be achieved, not whether it WAS.

| ID | Form | spaCy tokenization | Construction |
|----|------|--------------------|--------------|
| s453 | 离不开 | 离/不/开 (3 tokens) | Potential complement: "can't leave" |
| s479 | 找不到 | 找/不/到 (3 tokens) | Potential complement: "can't find" |

**CHAR.LENGTH relaxation has zero effect on Construction B.** These need a
separate potential-complement rule that handles the V+不+V2 infix structure.
Not in scope for this proposal.

### Tokenization interaction with monosyllabic resultatives

spaCy's behavior on monosyllabic resultatives creates an important asymmetry:

| Compound | spaCy tokenization | Lexical entry? | rslt rule fires? |
|----------|--------------------|----------------|------------------|
| 打死 | 打死 (1 token, VERB) | YES: 打死_v_1 (v_np_le, lexicon.tdl:43847) | NO — single token |
| 跑累 | 跑/累 (2 tokens, in "张三跑累了") | NO | FAILS in YY: 累 tagged VERB, grammar has 累_j_1 (adj) |
| 打死 (standalone) | 打死 (1 token) | YES | NO |

**Finding:** In YY-mode production, monosyllabic resultatives work ONLY when they
have compound lexical entries (打死_v_1). The rslt-compound-phrase rules are
effectively dead for monosyllabic pairs where spaCy merges them into one token.
When spaCy does separate them (跑/累 in sentence context), POS tag mismatches
(VERB vs grammar's adjective) can prevent the parse.

This means CHAR.LENGTH one on V1 is not actively protecting monosyllabic
resultatives in YY mode — they're handled by lexical entries. The constraint's
real effect is blocking multi-character V1, which is exactly the case we want
to address.

## CHAR.LENGTH one provenance

**git blame:** Line 2348, commit b0509d6d by sanghoun@gmail.com (SSH),
2015-04-08, "vv-compounds and A-not-A".

**Origin:** Upstream Zhong, original grammar developer. Not a May sprint addition.
The entire CHAR.LENGTH type hierarchy (`length`, `one`, `more-than-one`) was
introduced in this same commit alongside the resultative compound system.

**Linguistic rationale:** Monosyllabic V1+V2 is the productive core of Mandarin
resultative compounds (打死, 跑累, 吃饱, 看完, 哭红). Multi-character V1
resultatives (袭击致死) are rarer and more literary. The LENGTH one constraint
was a precision heuristic: limit the 8 rslt rules to the productive monosyllabic
core to prevent them from trying every adjacent V+V pair in the chart.

**The constraint is a containment mechanism, not a linguistic generalization.**
Multi-character V1 resultatives are grammatical Mandarin — the constraint exists
to limit chart cost, not to express a linguistic rule.

## V2-membership analysis

**V2 is an OPEN class.** Analysis of rslt-compound-phrase (zhong.tdl:2364-2371)
and all 10 instantiated subtypes:

### Parent type constraints on V2 (NON-HEAD-DTR)
```
lex-synsem    — must be lexical (bare, not phrasal)
LIGHT +       — no filled complements
+vj           — verb or adjective
AUX -         — not an auxiliary
EMPTY -       — not empty
BOUND na-or-- 
ASPECTED na-or--
MC na-or--
```

**NO CHAR.LENGTH constraint on V2 in the parent type or ANY subtype.**

### Subtype-level V2 constraints

| Subtype | V2 constraint | V2 class |
|---------|---------------|----------|
| rslt-12_123 | WCHAR "给" | CLOSED (literally 给) |
| rslt-123_123 | WCHAR "给" | CLOSED (literally 给) |
| rslt-1_12 (rules.tdl:264) | COMPS < [ OPT - ] > | Open (any transitive V/ADJ) |
| rslt-12_12 | (none beyond parent) | Open |
| rslt-1_1-sbj | (none beyond parent) | Open (intransitive only via COMPS < >) |
| rslt-1_1-obj | (none beyond parent) | Open (intransitive only) |
| rslt-1_1-ns | (none beyond parent) | Open (intransitive only) |
| rslt-12_1-sbj | (none beyond parent) | Open (intransitive V2) |
| rslt-12_1-obj | (none beyond parent) | Open (intransitive V2) |
| rslt-12_1-inv | (none beyond parent) | Open (intransitive V2) |

**Conclusion:** V2 is open in 8 of 10 subtypes. Any lexical verb or adjective
that satisfies the parent constraints can serve as V2. Only the 给-specific
rules close V2 to a single character.

## Must-NOT class: V+VP-complement pairs

**This is the chart bomb.**

Removing CHAR.LENGTH one from V1 allows rslt-compound-phrase to fire on ANY
pair of adjacent lexical verb/adjective edges where V1 is multi-character.

### Corpus measurement (zh_core_web_trf, 500-sample)

**160/500 sentences (32%)** contain at least one multi-character V1 adjacent to
a V/ADJ token. Each such pair would become a candidate for all 8 open rslt rules,
generating up to 8 unification attempts per pair.

### Representative false-positive pairs from the 500-sample

| Sentence | V1+V2 pair | Correct structure | Why NOT resultative |
|----------|------------|-------------------|---------------------|
| s2 | 没有+固定 | negation + verb | 没有 is AUX (may be filtered) |
| s5 | 传送+到 | V + directional complement | Legitimate resultative? Ambiguous |
| s6 | 足以+照亮 | "sufficient to illuminate" | V+VP complement |
| s9 | 认为+起源于 | "believe originated-in" | V+VP complement |
| s12 | 停止+相关 | "stop + related" | V+ADJ, not resultative |
| s32 | 企图+让 | "attempt to let" | V+VP complement |
| s36 | 开始+学习 | "begin studying" | V+VP complement |
| s37 | 警告+应 | "warn should" | V+modal |
| s38 | 可以+尝 | "can taste" | Modal+V (可以 is AUX, may be filtered) |
| s46 | 出面+声援 | "come forward to support" | V+VP complement |

### Existing constraint coverage

Some false positives are blocked by existing rslt-compound-phrase constraints:
- **AUX -** on V1: blocks 没有, 可以, 应该 (if tagged AUX in grammar)
- **COP -** on V1: blocks 是
- **EMPTY -** on both: blocks empty morphemes
- **lex-synsem** on V2: blocks phrasal V2 (but bare lexical verbs ARE lex-synsem)
- **LIGHT +** on V2: blocks V2 with filled complements (but unfilled V2 IS LIGHT +)

**NOT blocked:** 企图+让, 开始+学习, 认为+起源于, 停止+相关. In these, V2 appears
in the chart as a bare lexical entry (lex-synsem, LIGHT +) before its complements
are filled. rslt-compound-phrase would combine V1+V2 at the lexical level, producing
a spurious resultative edge alongside the correct head-comp edge.

### Scale of the problem

With 160/500 sentences affected and ~8 rslt rules per pair, removing LENGTH one
would add roughly **1,280+ unification attempts** across the corpus. Even with
AUX/COP filtering reducing this somewhat, the remaining V+VP-complement class
(企图+让, 开始+学习, 认为+起源于, etc.) is large and pervasive.

**This confirms the user's prediction: the one-line fix is a chart bomb.**

## Revised recommendation

**Option (a) — remove constraint entirely: NOT VIABLE.** 160/500 sentences hit,
open V2 class, massive false-positive surface.

**Option (d) — constrain V2 instead of / in addition to relaxing V1:**

The must-NOT class pairs share a property: V2 is a verb that TAKES complements
(让, 学习, 起源于). In genuine resultatives, V2 is typically a result-state
predicate (死, 累, 完, 好, 红, 到, 成, 开) — mostly monosyllabic, mostly
intransitive or adjective-like.

Possible V2 constraint strategies:
- (d1) Add CHAR.LENGTH one to V2 (NON-HEAD-DTR) — restricts V2 to monosyllabic
  result complements. Would cover 死, 累, 完, 好, 红, 到, 成, 开 but block
  致死 (2-char). s13's V2=致死 would still fail.
- (d2) Closed V2 lexical class via a feature (e.g. RESULT +) — requires tagging
  all result-complement verbs/adjectives. Most precise but most work.
- (d3) Relax V1 LENGTH but add V2 LENGTH one — allows multi-char V1 + monosyllabic
  V2 only. Covers s207 (伪装+成) and s356 (推迟+到) but NOT s13 (袭击+致死).

**Option (e) — don't change the parent type; add a new subtype for multi-char V1:**

Create a targeted subtype with additional constraints (e.g. V2 must be
monosyllabic, or V2 from a closed set) rather than relaxing the parent.
This preserves the existing monosyllabic system untouched.

**Current recommendation: DEFER pending empirical measurement.** The chart-bomb
risk at 160/500 sentences makes any unconstrained relaxation dangerous. The
correct path is one of:
1. Option (d3): relax V1, constrain V2 to monosyllabic — covers 2/3 acceptance
   cases (s207, s356) but not s13
2. Option (d2): closed V2 class — covers all 3 but requires grammar engineering
3. Empirical measurement of option (a) first — the 160/500 count is an upper
   bound; actual chart cost depends on how many pairs survive all constraints

## Case matrix (revised)

### Construction A acceptance cases (plain resultative)

| ID | Sentence | V1 | V2 | Expected rule | Current status |
|----|----------|----|----|---------------|----------------|
| s13 | 袭击 致死 | 袭击 (2-char) | 致死 (2-char) | rslt-12_1-obj | Wrong parse: nominalized 致死 as NP complement |
| s207 | 伪装 成 | 伪装 (2-char) | 成 (1-char) | rslt-12_12 or rslt-x_12 | No parse (chunk fails) |
| s356 | 推迟 到 | 推迟 (2-char) | 到 (1-char) | rslt-12_12 | No parse (chunk fails) |

### Construction B (V不V2 — out of scope)

| ID | Form | spaCy tokens | Status |
|----|------|-------------|--------|
| s453 | 离不开 | 离/不/开 | Needs separate potential-complement rule |
| s479 | 找不到 | 找/不/到 | Needs separate potential-complement rule |

### Must-NOT-parse cases

| Pattern | Example | Why not resultative |
|---------|---------|---------------------|
| V+VP-complement | 企图+让, 开始+学习 | V1 takes VP complement, not V-result |
| V+VP-complement | 认为+起源于, 停止+相关 | Same; V2 happens to be bare in chart |
| Negation+V | 没有+固定 | AUX + verb (may be filtered by AUX -) |
| Modal+V | 可以+尝 | AUX + verb (may be filtered by AUX -) |

**Ranking prediction for s13:** If the resultative rule lands via any option,
both analyses exist:
(1) rslt-12_1-obj(袭击, 致死) — correct resultative
(2) head-comp(袭击, bare-np(v-nominalization(致死))) — wrong nominalized-NP

The correct analysis must be the TOP reading. If the nominalized reading tops
after the rule lands, the nominalization mechanism is producing a preferred
wrong parse, and a constraint on nominalized-as-complement becomes necessary.

## Chart-cost projection

**Upper bound measured:** 160/500 sentences (32%) contain multi-char V1 + V/ADJ
pairs. With 8 open rslt rules, this produces ~1,280 additional unification
attempts across the 500-sample. Actual cost depends on how many pairs survive
AUX -, COP -, EMPTY -, ASPECTED na-or--, BARE na-or-- filtering.

**Must be measured empirically** if any option proceeds: p50/p95/max on the
500-sample, compared to Phase 1 baseline.

## Battery specification

1. **107-item MRS suite:** zero regressions (100/107 → ≥100/107)
2. **Targeted validation:** acceptance cases parse with correct rule
3. **s13 ranking check:** resultative reading must TOP the nominalized reading
4. **Must-NOT-parse check:** V+VP-complement pairs do NOT produce rslt readings
5. **Chart metrics:** p50/p95/max on 500-sample, compared to Phase 1 baseline
6. **500-sample smoke test:** zero regressions, gains counted
7. **Every gain tree-judged:** no sampling

## Scope limitations

This proposal does NOT address:
- **V不V2 potential complements** (找不到, 离不开): separate construction, separate rule needed
- **Monosyllabic resultatives in YY mode**: spaCy merges many (打死→1 token with lexical entry); those that are separated (跑/累) may fail on POS tag mismatch. This is a tokenizer/YY interaction issue, not a CHAR.LENGTH issue.
- **V2 character length constraints on subtypes**: no subtype adds CHAR.LENGTH on V2

## Ledger entries

**s13 status:** Live wrong parse on current HEAD. Sole reading is nominalized
misanalysis (致死 as NP object of 袭击). Tracked-wrong per interim-cost policy.
Disposition = resultative rule + ranking prediction. Must-block case #1 in
Phase 2's battery. Not a gain in verified-correct accounting.

**Construction split correction:** Original count of 5 V-resultative sentences
was wrong. 3 are plain resultatives (Construction A), 2 are V不V2 potential
complements (Construction B). Only Construction A is addressable by CHAR.LENGTH
relaxation. The 5→3 reduction does not change the queue position (3 < 10,
和_p retype still proceeds first).

**Chart-bomb finding:** 160/500 sentences (32%) have multi-char V1 + V/ADJ pairs.
V2 is open class (no LENGTH constraint, no lexical closure except 给-specific
rules). Unconstrained V1 relaxation would add ~1,280 unification attempts.
Options (d) and (e) proposed as alternatives to naive removal.

**7-failure diagnosis reversal:** The original "3 missing lexical entries"
disposition (把, 哪, 地) shipped without the existence grep. lex-base.tdl was not
searched — only lexicon.tdl, lexicon-core.tdl, and lexicon-new-confident.tdl
were checked. The reviewer accepted the diagnosis without demanding the search
method be shown. Both misses recorded: (1) the bot searched 3 of 7 lexicon files
and reported "no entry" without disclosing the search scope; (2) the review
accepted a claimed absence without a shown search.
