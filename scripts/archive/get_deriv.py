import subprocess, spacy, re, sys

nlp = spacy.load("zh_core_web_trf")
text = sys.argv[1]
grammar = sys.argv[2]

unseg = text.replace(' ', '')
doc = nlp(unseg)

repp = subprocess.run(
    ['../../../ace/target/release/ace', '-Ev', '-g', grammar],
    input=text, capture_output=True, text=True
)
tokens = []
for tok_str in repp.stdout.strip().split():
    m = re.match(r'(.+)<(\d+):(\d+)>', tok_str)
    if m:
        tokens.append((m.group(1), int(m.group(2)), int(m.group(3))))

yy_parts = []
for i, (form, start, end) in enumerate(tokens):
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

proc = subprocess.run(
    ['../../../ace/target/release/ace', '-g', grammar, '-yy', '-n5', '--timeout', '30'],
    input=yy_str, capture_output=True, text=True
)
print(proc.stdout[:3000])
