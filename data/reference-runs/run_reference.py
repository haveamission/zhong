#!/usr/bin/env python3.11
"""Full-corpus reference run pipeline.

Segments raw sentences with spaCy, runs YY pipeline, captures per-sentence:
- sentence_id, text, chunks, chunks_parsed
- readings, pedges, aedges
- best derivation tree (full ACE output)
- best MRS
- outcome class: PARSED / NO-PARSE / RESOURCE-EXHAUSTED / TIMEOUT / ERROR
- wall-clock time
- ACE stderr (for diagnosis)

Usage:
    python3.11 run_reference.py <grammar_image> <corpus_raw.txt> <output.jsonl>
"""
import subprocess, spacy, re, sys, json, time, os

ACE = '/Users/andy/Desktop/Projects/GrammarRuleGen/ace/target/release/ace'
SPLIT_PUNCT = set('。！？；，.!?;')
TIMEOUT = 30
ACE_FLAGS = ['-yy', '-n1', '--tsdb-stdout', '--timeout', str(TIMEOUT)]

def split_sentence(segmented_line):
    tokens = segmented_line.split()
    chunks, current = [], []
    for tok in tokens:
        current.append(tok)
        if tok in SPLIT_PUNCT:
            chunks.append(' '.join(current))
            current = []
    if current:
        chunks.append(' '.join(current))
    return [c for c in chunks if c.strip()]

def align(repp_tokens, spacy_tokens):
    result = []
    for tok_text, cfrom, cto in repp_tokens:
        best_tag, best_overlap = "NN", 0
        for stok in spacy_tokens:
            ov = max(0, min(cto, stok['idx_end']) - max(cfrom, stok['idx_start']))
            if ov > best_overlap:
                best_overlap = ov
                best_tag = stok['tag']
        if best_overlap == 0:
            if re.match(r'^[a-zA-Z]', tok_text): best_tag = "FW"
            elif re.match(r'^[0-9]', tok_text): best_tag = "CD"
            elif re.match(r'^[。，！？；：、\u201c\u201d\u2018\u2019（）《》·]$', tok_text): best_tag = "PU"
        result.append({'text': tok_text, 'tag': best_tag, 'prob': 1.0, 'cfrom': cfrom, 'cto': cto})
    return result

def build_yy(tagged):
    parts = []
    for i, t in enumerate(tagged):
        esc = t['text'].replace('"', '\\"')
        parts.append(f'({i}, {i}, {i+1}, <{t["cfrom"]}:{t["cto"]}>, 1, "{esc}", 0, "null", "{t["tag"]}" {t["prob"]:.4f})')
    return ' '.join(parts)

def classify_outcome(readings, stderr_text):
    if readings > 0:
        return "PARSED"
    if "hit RAM limit" in stderr_text:
        return "RESOURCE-EXHAUSTED"
    if "timed out" in stderr_text or "timeout" in stderr_text.lower():
        return "TIMEOUT"
    if readings == 0:
        return "NO-PARSE"
    return "ERROR"

def parse_tsdb_line(line):
    """Parse a tsdb-stdout line into components."""
    result = {}
    readings_m = re.search(r'\(:readings \. (\d+)\)', line)
    pedges_m = re.search(r'\(:pedges \. (\d+)\)', line)
    aedges_m = re.search(r'\(:aedges \. (\d+)\)', line)
    result['readings'] = int(readings_m.group(1)) if readings_m else 0
    result['pedges'] = int(pedges_m.group(1)) if pedges_m else 0
    result['aedges'] = int(aedges_m.group(1)) if aedges_m else 0

    # ACE tsdb format: (:derivation ."...") (:mrs ."...")
    # Content contains escaped quotes \" — use greedy match between the markers
    deriv_m = re.search(r'\(:derivation \."(.*?)"\) \(:mrs', line)
    if not deriv_m:
        deriv_m = re.search(r'\(:derivation \.?"(.*?)"\) \(:mrs', line)
    if not deriv_m:
        # Try broader: derivation up to ") (:mrs or ") (:flags
        deriv_m = re.search(r'\(:derivation \.?"(.+?)"\) \(:', line)
    result['derivation'] = deriv_m.group(1) if deriv_m else ""

    mrs_m = re.search(r'\(:mrs \.?"(.*?)"\) \(:flags', line)
    if not mrs_m:
        mrs_m = re.search(r'\(:mrs \.?"(.+?)"\)', line)
    result['mrs'] = mrs_m.group(1) if mrs_m else ""

    return result

def main():
    grammar = sys.argv[1]
    corpus_file = sys.argv[2]
    output_file = sys.argv[3]

    resume_from = 0
    if os.path.exists(output_file):
        with open(output_file) as f:
            resume_from = sum(1 for _ in f)
        print(f"Resuming from sentence {resume_from}", file=sys.stderr)

    print("Loading spaCy zh_core_web_trf...", file=sys.stderr)
    nlp = spacy.load("zh_core_web_trf")
    nlp.max_length = 2_000_000

    sentences = [l.strip() for l in open(corpus_file) if l.strip()]
    print(f"Corpus: {len(sentences)} sentences, grammar: {grammar}", file=sys.stderr)

    # Segment all sentences first
    print("Segmenting with spaCy...", file=sys.stderr)
    segmented = []
    batch_size = 256
    for batch_start in range(0, len(sentences), batch_size):
        batch = sentences[batch_start:batch_start + batch_size]
        docs = list(nlp.pipe(batch, batch_size=batch_size))
        for doc in docs:
            segmented.append(' '.join(t.text for t in doc))
        if (batch_start + batch_size) % 1000 == 0:
            print(f"  Segmented {min(batch_start + batch_size, len(sentences))}/{len(sentences)}...", file=sys.stderr)

    print(f"Segmentation complete. POS tagging chunks...", file=sys.stderr)

    out_f = open(output_file, 'a')

    for si in range(resume_from, len(sentences)):
        sent_raw = sentences[si]
        sent_seg = segmented[si]
        t_start = time.time()

        chunks = split_sentence(sent_seg)
        chunks_parsed = 0
        chunk_results = []
        sentence_stderr = []

        for ci, chunk in enumerate(chunks):
            # POS tag this chunk
            doc = nlp(chunk)
            spacy_toks = [{'text': t.text, 'tag': t.tag_, 'idx_start': t.idx, 'idx_end': t.idx + len(t.text)} for t in doc]

            # REPP
            repp = subprocess.run([ACE, '-Ev', '-g', grammar], input=chunk, capture_output=True, text=True)
            repp_tokens = []
            for rline in repp.stdout.strip().split('\n'):
                rline = rline.strip()
                if not rline: continue
                for m in re.finditer(r'(\S+)<(\d+):(\d+)>', rline):
                    repp_tokens.append((m.group(1), int(m.group(2)), int(m.group(3))))

            if not repp_tokens:
                chunk_results.append({'chunk': chunk, 'parsed': False, 'readings': 0, 'pedges': 0, 'derivation': '', 'mrs': '', 'stderr': ''})
                continue

            tagged = align(repp_tokens, spacy_toks)
            yy = build_yy(tagged)

            # Parse
            proc = subprocess.run(
                [ACE, '-g', grammar] + ACE_FLAGS,
                input=yy.encode('utf-8'), stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )
            stdout = proc.stdout.decode('utf-8', errors='replace').strip()
            stderr = proc.stderr.decode('utf-8', errors='replace').strip()
            sentence_stderr.append(stderr)

            # Parse tsdb output
            tsdb_lines = [l for l in stdout.split('\n') if l.strip() and '(:readings' in l]
            if tsdb_lines:
                parsed_data = parse_tsdb_line(tsdb_lines[0])
                if parsed_data['readings'] > 0:
                    chunks_parsed += 1
                chunk_results.append({
                    'chunk': chunk,
                    'parsed': parsed_data['readings'] > 0,
                    'readings': parsed_data['readings'],
                    'pedges': parsed_data['pedges'],
                    'aedges': parsed_data['aedges'],
                    'derivation': parsed_data['derivation'],
                    'mrs': parsed_data['mrs'],
                    'stderr': stderr
                })
            else:
                chunk_results.append({'chunk': chunk, 'parsed': False, 'readings': 0, 'pedges': 0, 'aedges': 0, 'derivation': '', 'mrs': '', 'stderr': stderr})

        t_elapsed = time.time() - t_start

        # Aggregate sentence-level results
        total_readings = sum(c['readings'] for c in chunk_results)
        total_pedges = sum(c['pedges'] for c in chunk_results)
        total_aedges = sum(c.get('aedges', 0) for c in chunk_results)
        all_chunks_parsed = all(c['parsed'] for c in chunk_results) if chunk_results else False
        full_stderr = '\n'.join(sentence_stderr)

        # Sentence parses if ALL chunks parse
        sentence_parsed = all_chunks_parsed and len(chunk_results) > 0
        sentence_readings = min(c['readings'] for c in chunk_results) if chunk_results else 0

        outcome = classify_outcome(sentence_readings if sentence_parsed else 0, full_stderr)

        record = {
            'id': si,
            'text_raw': sent_raw,
            'text_seg': sent_seg,
            'chunks': len(chunks),
            'chunks_parsed': chunks_parsed,
            'readings': sentence_readings if sentence_parsed else 0,
            'pedges': total_pedges,
            'aedges': total_aedges,
            'outcome': outcome,
            'wall_seconds': round(t_elapsed, 3),
            'derivation': ' ||| '.join(c['derivation'] for c in chunk_results if c.get('derivation')),
            'mrs': ' ||| '.join(c['mrs'] for c in chunk_results if c.get('mrs')),
            'stderr': full_stderr[:500] if 'RAM limit' in full_stderr or 'timed out' in full_stderr else '',
            'chunk_detail': [{'chunk': c['chunk'], 'readings': c['readings'], 'pedges': c['pedges'], 'aedges': c.get('aedges', 0), 'parsed': c['parsed']} for c in chunk_results]
        }

        out_f.write(json.dumps(record, ensure_ascii=False) + '\n')
        out_f.flush()

        if (si + 1) % 100 == 0:
            parsed_so_far = si + 1 - resume_from
            print(f"  {si+1}/{len(sentences)} ({t_elapsed:.1f}s this item)...", file=sys.stderr)

    out_f.close()
    print(f"Complete. Output: {output_file}", file=sys.stderr)

if __name__ == '__main__':
    main()
