#!/usr/bin/env python3.11
"""Full-corpus run for the 26-entry batch image."""
import json, subprocess, re, sys, time, os

ACE = "/Users/andy/Desktop/Projects/GrammarRuleGen/ace/target/release/ace"
IMAGE = "/Users/andy/Desktop/Projects/GrammarRuleGen/zhs.image"
SCRIPT = "/Users/andy/Desktop/Projects/GrammarRuleGen/scripts/yy_batch2.py"
CORPUS = "/Users/andy/Desktop/Projects/ace-rs/corpus_results/zhs_prod/ace.jsonl"
OUTFILE = "/Users/andy/Desktop/Projects/GrammarRuleGen/data/reference-runs/results_batch1_da7c8ab8.jsonl"

# Extract raw sentences
sentences = []
with open(CORPUS) as f:
    for line in f:
        if line.strip():
            rec = json.loads(line)
            sentences.append(rec['sentence'])

print(f"Corpus: {len(sentences)} sentences", file=sys.stderr)

# Write to temp file for yy_batch2.py (it needs pre-segmented input)
# Actually yy_batch2.py does its own segmentation internally
# But test_sample_500_spacy.txt is pre-segmented... let me check the script

# The reference run used run_reference.py which handles raw→segmented→YY→parse
# yy_batch2.py takes pre-segmented input
# I need to segment first, then feed to yy_batch2.py

# Use spaCy to segment
import spacy
print("Loading spaCy zh_core_web_trf...", file=sys.stderr)
nlp = spacy.load("zh_core_web_trf")

segmented = []
for i, sent in enumerate(sentences):
    doc = nlp(sent)
    seg = " ".join(token.text for token in doc)
    segmented.append(seg)
    if (i+1) % 1000 == 0:
        print(f"  segmented {i+1}/{len(sentences)}", file=sys.stderr)

tmpfile = "/tmp/fullcorpus_segmented.txt"
with open(tmpfile, 'w') as f:
    for s in segmented:
        f.write(s + '\n')

print(f"Segmentation complete. Running yy_batch2.py...", file=sys.stderr)

# Run yy_batch2.py
tsvfile = "/tmp/fullcorpus_batch1.tsv"
stderrfile = "/tmp/fullcorpus_batch1_stderr.log"
cmd = f"python3.11 {SCRIPT} --ace {ACE} --grammar {IMAGE} < {tmpfile} > {tsvfile} 2>{stderrfile}"
t0 = time.time()
os.system(cmd)
elapsed = time.time() - t0
print(f"Parse complete in {elapsed/3600:.1f}h", file=sys.stderr)

# Parse results into JSONL matching the reference format
results = []
tsv_lines = open(tsvfile).readlines()
for i, (sent_raw, sent_seg, tsv_line) in enumerate(zip(sentences, segmented, tsv_lines)):
    # Parse the tsdb line
    readings_m = re.search(r'\(:readings \. (\d+)\)', tsv_line)
    pedges_m = re.search(r'\(:pedges \. (\d+)\)', tsv_line)
    deriv_m = re.search(r'\(:derivation \. "(.*?)"\)\s*\(:mrs', tsv_line)
    mrs_m = re.search(r'\(:mrs \. "(.*?)"\)\s*$', tsv_line)
    
    readings = int(readings_m.group(1)) if readings_m else 0
    pedges = int(pedges_m.group(1)) if pedges_m else 0
    derivation = deriv_m.group(1) if deriv_m else ""
    mrs = mrs_m.group(1) if mrs_m else ""
    
    # Determine outcome (simplified - no chunk detail in tsdb output)
    if readings > 0:
        outcome = "PARSED"
    else:
        outcome = "NO-PARSE"
    
    results.append({
        "id": i,
        "text_raw": sent_raw,
        "text_seg": sent_seg,
        "readings": readings,
        "pedges": pedges,
        "outcome": outcome,
        "derivation": derivation,
        "mrs": mrs,
    })

with open(OUTFILE, 'w') as f:
    for r in results:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')

parsed = sum(1 for r in results if r['outcome'] == 'PARSED')
print(f"\nResults: {parsed}/{len(results)} PARSED", file=sys.stderr)
print(f"Output: {OUTFILE}", file=sys.stderr)
