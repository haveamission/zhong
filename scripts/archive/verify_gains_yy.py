import subprocess, re, sys, json

# Sentences to verify (representative sample of gains)
verify = {
    38: "据估计，十月份的失业率可能会下降 5 ％ 左右。",
    516: "工作人员周日试图控制原油在受保护湿地的扩散。",
    2824: "他身后留下妻子、两个 儿子和四个孙子。",
    6595: "对方咳嗽了一 声，站起来慢慢走到窗前。",
    9438: "服务员走了以后，两个人对视了一秒，都笑了。",
    8579: "目前尚未有任何刑事指控。",
}

import spacy
nlp = spacy.load("zh_core_web_trf")

ace = 'ace/target/release/ace'
grammar = 'zhs.image'

for sid, raw in verify.items():
    # Segment
    proc = subprocess.run(['python3.11', 'scripts/segment.py'],
                         input=raw+'\n', capture_output=True, text=True)
    seg = proc.stdout.strip()
    
    # Split on punct
    SPLIT_PUNCT = set('。！？；，.!?;')
    tokens = seg.split()
    chunks = []
    current = []
    for tok in tokens:
        current.append(tok)
        if tok in SPLIT_PUNCT:
            chunks.append(' '.join(current))
            current = []
    if current:
        chunks.append(' '.join(current))
    
    print(f"=== sid={sid} ===")
    print(f"raw: {raw}")
    print(f"seg: {seg}")
    print(f"chunks: {len(chunks)}")
    
    for ci, chunk in enumerate(chunks):
        # POS tag
        doc = nlp(chunk)
        spacy_toks = [{'text': t.text, 'tag': t.tag_, 'idx_start': t.idx, 'idx_end': t.idx+len(t.text)} for t in doc]
        
        # REPP
        proc = subprocess.run([ace, '-Ev', '-g', grammar], input=chunk+'\n', capture_output=True, text=True)
        repp_toks = []
        for m in re.finditer(r'(\S+)<(\d+):(\d+)>', proc.stdout):
            repp_toks.append((m.group(1), int(m.group(2)), int(m.group(3))))
        
        if not repp_toks:
            print(f"  chunk {ci}: REPP failed")
            continue
        
        # Align
        tagged = []
        for tok_text, cfrom, cto in repp_toks:
            best_tag, best_overlap = "NN", 0
            for stok in spacy_toks:
                ov = max(0, min(cto, stok['idx_end']) - max(cfrom, stok['idx_start']))
                if ov > best_overlap:
                    best_overlap = ov
                    best_tag = stok['tag']
            tagged.append({'text': tok_text, 'tag': best_tag, 'cfrom': cfrom, 'cto': cto})
        
        # Build YY
        parts = []
        for i, t in enumerate(tagged):
            esc = t['text'].replace('"', '\\"')
            parts.append(f'({i}, {i}, {i+1}, <{t["cfrom"]}:{t["cto"]}>, 1, "{esc}", 0, "null", "{t["tag"]}" 1.0000)')
        yy = ' '.join(parts)
        
        # Parse
        proc = subprocess.run([ace, '-g', grammar, '-yy', '-1', '--tsdb-stdout', '--timeout', '30'],
                             input=yy+'\n', capture_output=True, text=True)
        out = proc.stdout.strip()
        
        # Extract readings and derivation
        rm = re.search(r'\(:readings \. (\d+)\)', out)
        readings = int(rm.group(1)) if rm else 0
        
        # Extract derivation
        dm = re.search(r'\(:derivation \. "(.*?)"\)\s*\(:mrs', out, re.DOTALL)
        if not dm:
            dm = re.search(r'\(:derivation \. "(.*?)"\)', out, re.DOTALL)
        deriv = dm.group(1) if dm else "(no derivation)"
        
        # Extract lex entries from derivation
        entries = re.findall(r'\d+ ([\w-]+) \S+ \d+ \d+ \(?"', deriv)
        
        print(f"  chunk {ci} [{chunk}]: {readings} reading(s)")
        print(f"    entries: {entries}")
    print()
