import csv
from collections import defaultdict

sentence_verdicts = defaultdict(list)
with open('/tmp/regression_sweep.tsv') as f:
    reader = csv.DictReader(f, delimiter='\t')
    for row in reader:
        sentence_verdicts[row['sid']].append(row)

for sid, rows in sorted(sentence_verdicts.items()):
    verdicts = set(r['verdict'] for r in rows)
    if verdicts <= {'c'}:
        print(f'sid={sid}:')
        for r in rows:
            print(f'  surface={r["surface"]} generic={r["generic_type"]} verdict={r["verdict"]}')
            print(f'    chunk: {r["chunk_text"]}')
            print(f'    warrant: {r["warrant"]}')
