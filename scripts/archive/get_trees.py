import sys, subprocess, re, spacy

ace = sys.argv[1]
grammar = sys.argv[2]
text = sys.argv[3]

nlp = spacy.load("zh_core_web_trf")

# Split on punctuation like yy_batch2
chunks = re.split(r'(?<=[。！？；，.!?;])', text)
chunks = [c.strip() for c in chunks if c.strip()]

for ci, chunk in enumerate(chunks):
    doc = nlp(chunk)
    # Build fallback YY from spaCy tokens
    parts = []
    pos = 0
    for i, tok in enumerate(doc):
        esc = tok.text.replace('"', '\\"')
        cfrom = tok.idx
        cto = cfrom + len(tok.text)
        parts.append(f'({i}, {i}, {i+1}, <{cfrom}:{cto}>, 1, "{esc}", 0, "null", "{tok.pos_}" 1.0000)')
        pos += len(tok.text) + 1
    yy = ' '.join(parts)
    
    # Also try with REPP
    repp = subprocess.run([ace, '-g', grammar, '-Ev'],
                          input=chunk + '\n', capture_output=True, text=True)
    
    # Parse with tree output
    result = subprocess.run([ace, '-g', grammar, '-yy', '-1', '--timeout', '30'],
                            input=yy + '\n', capture_output=True, text=True)
    
    print(f"=== chunk {ci}: {chunk} ===")
    if result.stdout.strip():
        for line in result.stdout.strip().split('\n'):
            if not line.startswith('NOTE:'):
                print(line)
    else:
        print("(no parse)")
    print()
