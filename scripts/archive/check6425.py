import json

f06_path = '/Users/andy/Desktop/Projects/GrammarRuleGen/data/reference-runs/results_f06eb12.jsonl'
d67_path = '/Users/andy/Desktop/Projects/GrammarRuleGen/data/reference-runs/results_d6713b1.jsonl'
f06 = {}
d67 = {}
with open(f06_path) as f:
    for line in f:
        if line.strip():
            rec = json.loads(line.strip())
            f06[rec['id']] = rec
with open(d67_path) as f:
    for line in f:
        if line.strip():
            rec = json.loads(line.strip())
            d67[rec['id']] = rec

sid = 6425
fr = f06[sid]
dr = d67[sid]
print(f"f06: outcome={fr['outcome']} chunks_parsed={fr.get('chunks_parsed')}")
print(f"d67: outcome={dr['outcome']} chunks_parsed={dr.get('chunks_parsed')}")
for i, c in enumerate(fr.get('chunk_detail', [])):
    dc = dr.get('chunk_detail', [])[i] if i < len(dr.get('chunk_detail', [])) else {}
    print(f"  chunk[{i}] f06_parsed={c.get('parsed')} d67_parsed={dc.get('parsed')} text={c['chunk'][:50]}")
