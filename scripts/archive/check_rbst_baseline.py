import subprocess, spacy, re, sys

nlp = spacy.load("zh_core_web_trf")
grammar = "/tmp/zhs_e7d6715.image"
ace = "../../../ace/target/release/ace"

# Get baseline parsed indices
parsed_indices = []
with open('/tmp/diff_baseline.tsv') as f:
    for line in f:
        m = re.match(r'\((\d+)\) \(:readings \. (\d+)\)', line)
        if m and int(m.group(2)) > 0:
            parsed_indices.append(int(m.group(1)))

# Get all sentences
with open('../../../test_sample_500_spacy.txt') as f:
    all_sentences = [l.strip() for l in f]

# Punctuation split (matching yy_batch2)
punct_chars = set('。！？；，.!?;')

rbst_sentences = []

for idx in parsed_indices:
    sent = all_sentences[idx]
    tokens = sent.split()
    
    # Split into chunks at punctuation
    chunks = []
    current = []
    for t in tokens:
        if t in punct_chars:
            if current:
                chunks.append(' '.join(current))
            current = []
        else:
            current.append(t)
    if current:
        chunks.append(' '.join(current))
    
    for ci, chunk in enumerate(chunks):
        unseg = chunk.replace(' ', '')
        if not unseg:
            continue
        doc = nlp(unseg)
        
        # REPP
        repp = subprocess.run(
            [ace, '-Ev', '-g', grammar],
            input=chunk, capture_output=True, text=True
        )
        repp_tokens = []
        for tok_str in repp.stdout.strip().split():
            m2 = re.match(r'(.+)<(\d+):(\d+)>', tok_str)
            if m2:
                repp_tokens.append((m2.group(1), int(m2.group(2)), int(m2.group(3))))
        
        if not repp_tokens:
            continue
        
        # Build YY
        yy_parts = []
        for i, (form, start, end) in enumerate(repp_tokens):
            pos = 'X'
            for t in doc:
                if t.idx >= start and t.idx < end:
                    pos = t.pos_
                    break
                elif t.idx <= start and t.idx + len(t.text) > start:
                    pos = t.pos_
                    break
            yy_parts.append(f'({i}, {i}, {i+1}, 1, "{form}" "{pos}", 0, "null")')
        
        yy_str = ' '.join(yy_parts)
        
        # Parse with derivation (up to 50 readings)
        proc = subprocess.run(
            [ace, '-g', grammar, '-yy', '-n50', '--timeout', '30'],
            input=yy_str, capture_output=True, text=True
        )
        
        if 'rbst-np-place-adp' in proc.stdout:
            # Count readings with and without
            readings = proc.stdout.strip().split('\n')
            readings = [r for r in readings if r.strip() and not r.startswith('NOTE:') and not r.startswith('SENT:') and not r.startswith('[')]
            total_r = len(readings)
            rbst_r = sum(1 for r in readings if 'rbst-np-place-adp' in r)
            
            rbst_sentences.append({
                'idx': idx,
                'chunk': ci,
                'chunk_text': chunk[:60],
                'total_readings': total_r,
                'rbst_readings': rbst_r,
                'all_rbst': rbst_r == total_r
            })
            print(f's{idx} chunk{ci}: {rbst_r}/{total_r} readings use rbst ({chunk[:50]}...)', flush=True)

print(f'\n=== SUMMARY ===')
print(f'Total baseline sentences: {len(parsed_indices)}')
print(f'Sentences with rbst-np-place-adp in any reading: {len(set(s["idx"] for s in rbst_sentences))}')
all_rbst_sents = set(s["idx"] for s in rbst_sentences if s["all_rbst"])
print(f'Sentences where ALL readings use rbst (would be lost): {len(all_rbst_sents)} — {sorted(all_rbst_sents)}')
