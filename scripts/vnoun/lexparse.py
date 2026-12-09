"""lexparse.py <zhs dir> <out.json>: entries of the lexicon files: name, type, stem (joined), file, line."""
import re, sys, json, os, collections
Z = sys.argv[1]
files = ['lex-base.tdl', 'lex-symbols.tdl', 'lex-classifiers.tdl', 'lexicon.tdl', 'lexicon-core.tdl', 'lexicon-new-confident.tdl']
out = []
for fn in files:
    txt = open(os.path.join(Z, fn), encoding='utf-8').read()
    for m in re.finditer(r'^([^\s;:][^\s]*) := ([A-Za-z0-9_\-]+)\s*&?(.*?)\.\s*$', txt, re.M | re.S):
        pass
    # simpler: split on entry starts
    starts = [m for m in re.finditer(r'^(\S+) := (\S+?)(?: &|\s|$)', txt, re.M)]
    for i, m in enumerate(starts):
        body = txt[m.start(): starts[i + 1].start() if i + 1 < len(starts) else len(txt)]
        st = re.search(r'STEM < ((?:"[^"]*"\s*)+)>', body)
        stem = ''.join(re.findall(r'"([^"]*)"', st.group(1))) if st else None
        out.append(dict(name=m.group(1), type=m.group(2).rstrip('&'), stem=stem, file=fn,
                        line=txt.count('\n', 0, m.start()) + 1))
json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False)
c = collections.Counter(e['name'] for e in out)
print(len(out), 'entries;', 'defined twice:', [n for n, k in c.items() if k > 1])
print('verb entries', sum(e['type'].startswith('v_') for e in out))
