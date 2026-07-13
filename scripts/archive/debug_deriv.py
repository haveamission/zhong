#!/usr/bin/env python3
import json

f06 = {}
with open('/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/data/reference-runs/results_f06eb12.jsonl') as f:
    for line in f:
        obj = json.loads(line)
        f06[obj['id']] = obj

d67 = {}
with open('/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/data/reference-runs/results_d6713b1.jsonl') as f:
    for line in f:
        obj = json.loads(line)
        d67[obj['id']] = obj

count = 0
for sid in sorted(d67):
    if d67[sid]['outcome'] == 'PARSED' and f06.get(sid, {}).get('outcome', '') != 'PARSED':
        deriv = d67[sid].get('derivation', '')
        if deriv and len(deriv) > 50:
            print(f"=== ID {sid} ===")
            print(repr(deriv[:1200]))
            print()
            count += 1
            if count >= 3:
                break
