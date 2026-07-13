import subprocess, spacy, re, sys

nlp = spacy.load("zh_core_web_trf")
grammar = "/tmp/zhs_e7d6715.image"
ace = "../../../ace/target/release/ace"

parsed_indices = []
with open('/tmp/diff_baseline.tsv') as f:
    for line in f:
        m = re.match(r'\((\d+)\) \(:readings \. (\d+)\)', line)
        if m and int(m.group(2)) > 0:
            parsed_indices.append(int(m.group(1)))

with open('../../../test_sample_500_spacy.txt') as f:
    all_sentences = [l.strip() for l in f]

punct_chars = set('。！？；，.!?;')

rbst_sentences = []
all_rbst_chunks = {}  # idx -> list of (chunk_idx, all_rbst?)

for idx in parsed_indices:
    sent = all_sentences[idx]
    tokens = sent.split()
    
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
        
        repp = subprocess.run(
            [ace, '-Ev', '-g', grammar],
            input=chunk, capture_output=True, text=True, errors='replace'
        )
        repp_tokens = []
        for tok_str in repp.stdout.strip().split():
            m2 = re.match(r'(.+)<(\d+):(\d+)>', tok_str)
            if m2:
                repp_tokens.append((m2.group(1), int(m2.group(2)), int(m2.group(3))))
        
        if not repp_tokens:
            continue
        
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
        
        try:
            proc = subprocess.run(
                [ace, '-g', grammar, '-yy', '-n50', '--timeout', '30'],
                input=yy_str, capture_output=True, text=True, errors='replace'
            )
        except Exception as e:
            print(f's{idx} chunk{ci}: ERROR {e}', flush=True)
            continue
        
        if 'rbst-np-place-adp' in proc.stdout:
            readings = proc.stdout.strip().split('\n')
            readings = [r for r in readings if r.strip() and not r.startswith('NOTE:') and not r.startswith('SENT:') and not r.startswith('[')]
            total_r = len(readings)
            rbst_r = sum(1 for r in readings if 'rbst-np-place-adp' in r)
            
            is_all = rbst_r == total_r and total_r > 0
            rbst_sentences.append({
                'idx': idx, 'chunk': ci,
                'chunk_text': chunk[:60],
                'total_readings': total_r,
                'rbst_readings': rbst_r,
                'all_rbst': is_all
            })
            if idx not in all_rbst_chunks:
                all_rbst_chunks[idx] = []
            all_rbst_chunks[idx].append((ci, is_all))
            
            print(f's{idx} chunk{ci}: {rbst_r}/{total_r} readings use rbst {"[ALL]" if is_all else ""} ({chunk[:50]}...)', flush=True)

print(f'\n=== SUMMARY ===')
unique_sents = set(s["idx"] for s in rbst_sentences)
print(f'Total baseline sentences checked: {len(parsed_indices)}')
print(f'Sentences with rbst in any reading: {len(unique_sents)}')

# A sentence loses its parse only if ALL chunks that previously parsed
# have ALL readings going through rbst. Actually, it's more nuanced:
# if ANY chunk has ALL readings through rbst, that chunk goes to 0,
# and the whole sentence goes to 0 (min of chunk readings).
all_rbst_sents = set()
for idx, chunk_info in all_rbst_chunks.items():
    if any(is_all for _, is_all in chunk_info):
        all_rbst_sents.add(idx)

print(f'Sentences with at least one chunk where ALL readings use rbst: {len(all_rbst_sents)}')
print(f'These sentences: {sorted(all_rbst_sents)}')
