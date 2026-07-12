# Reference Runs — Full Corpus

## Run Date
2026-07-11

## Corpus
- Source: `~/Desktop/Projects/ace-rs/corpus_results/zhs_prod/ace.jsonl`
- Sentences: 9,752 (one extra vs the documented 9,751 — corpus_raw.txt has 9,752 lines)
- Raw text extracted to `corpus_raw.txt`
- MD5 corpus_raw.txt: `73573e88ec4f6ce5b32a4ce0763b3c27`

## Grammar Images

| Grammar | Commit | Description | Types | Rules | Lex | MD5 |
|---------|--------|-------------|-------|-------|-----|-----|
| zhs_f06eb12.image | f06eb12 | Untouched Zhong (Francis Bond, Mar 13) | 57402 | 61 | 38890 | e159f80acf7f2dfec1d219490f601cdb |
| zhs_d6713b1.image | d6713b1 | Current HEAD (feature/grammar-improvements) | 71040 | 70 | 46354 | bf9580ab36ad13d8315b0416f2ca8e2d |

## Pipeline Configuration (identical for both runs)

- **Segmenter:** spaCy 3.8.3, model zh_core_web_trf 3.8.0
- **POS tagger:** spaCy zh_core_web_trf (same model)
- **REPP:** ACE `-Ev` mode (reads vanilla.rpp from grammar image)
- **Sentence splitting:** on 。！？；，.!?; (production behavior)
- **YY lattice:** REPP tokens aligned to spaCy POS tags by character offset
- **Parse flags:** `-yy -n1 --tsdb-stdout --timeout 30`
- **RAM limit:** ACE default (1.5GB)
- **Sentence is PARSED iff ALL chunks parse (≥1 reading each)**

## ACE Binary
- Path: `ace/target/release/ace`
- Built from: ace-c2rust (Rust port)
- Supports: negated position constraints, bridge-dump compilation

## Pipeline Script
- `run_reference.py` (version in this directory)
- Python 3.11

## Output Files

| File | Records | MD5 |
|------|---------|-----|
| `results_f06eb12.jsonl` | 9,752 | `1148c1f21be78a876ddb04070ffcade9` |
| `results_d6713b1.jsonl` | 9,752 | `31177ba29db40dd7493638c5c115cce6` |

## Output Schema (JSONL, one record per sentence)
```json
{
  "id": 0,
  "text_raw": "原始未分词文本",
  "text_seg": "分 好 词 的 文本",
  "chunks": 3,
  "chunks_parsed": 2,
  "readings": 1,
  "pedges": 1234,
  "outcome": "PARSED|NO-PARSE|RESOURCE-EXHAUSTED|TIMEOUT|ERROR",
  "wall_seconds": 1.234,
  "derivation": "full ACE derivation tree ||| per chunk",
  "mrs": "full MRS ||| per chunk",
  "stderr": "only populated for RESOURCE-EXHAUSTED/TIMEOUT",
  "chunk_detail": [{"chunk": "...", "readings": 1, "pedges": 500, "parsed": true}]
}
```

## Outcome Classification Rules
- **PARSED**: all chunks have ≥1 reading
- **RESOURCE-EXHAUSTED**: ACE stderr contains "hit RAM limit"
- **TIMEOUT**: ACE stderr contains "timed out"
- **NO-PARSE**: 0 readings, no resource/timeout indication
- **ERROR**: unexpected failure

## Known Limitation: Best-Reading Only (n=1)

This dataset captures only the top-ranked reading per chunk. Consequences:

- **Type B misparses invisible at data level.** When the correct parse exists at rank 2+ 
  but a wrong analysis wins rank 1, this dataset shows only the wrong analysis. The 
  500-sample investigation established that at least 4 of 94 gained sentences fall in 
  this category (correct parse exists at R2-R5, wrong entry wins R1).
- **"Top reading wrong" ≠ "grammar can't."** Analysis must not conflate these. A sentence 
  flagged by misparse signatures in this dataset may still have a correct parse at lower 
  rank — the signature means "best reading is wrong," not "only reading is wrong."
- **MaxEnt retraining will need separate capture.** A targeted multi-reading run (n=10+) 
  on signature-flagged sentences is required to assess whether correct paths exist for 
  ranking improvement. That is a different-sized job and not part of this artifact.

## Resume Discipline

If either run dies partway (RAM, timeout, disk), resume from the last completed 
sentence with identical conditions. Never restart with adjusted settings. If conditions 
must change, the whole run restarts from zero and this README records why.

Run restarts to date:
- f06eb12 run: restarted once at sentence 0 (2026-07-11 22:38) — derivation/MRS 
  regex was incorrect, producing empty fields for PARSED records. Fixed regex, deleted 
  partial output (23 records), restarted clean. No condition change to parse behavior.
