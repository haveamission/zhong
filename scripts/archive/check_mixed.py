import csv
from collections import defaultdict

sentence_verdicts = defaultdict(list)
with open('/tmp/regression_sweep.tsv') as f:
    reader = csv.DictReader(f, delimiter='\t')
    for row in reader:
        sentence_verdicts[row['sid']].append(row)

for sid, rows in sorted(sentence_verdicts.items()):
    verdicts = set(r['verdict'] for r in rows)
    if len(verdicts) > 1 and 'a' not in verdicts and 'c-fix' not in verdicts:
        print(f'sid={sid} verdicts={verdicts}:')
        for r in rows:
            print(f'  {r["verdict"]}: surface={r["surface"]} generic={r["generic_type"]} explicit={r["explicit_entry"]}({r["explicit_type"]})')
        print()
