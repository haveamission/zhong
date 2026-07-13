#!/usr/bin/env python3.11
"""Extract rbst-np-place-adp constituents from derivation trees."""
import re, sys

for line in sys.stdin:
    line = line.strip()
    if not line or line.startswith('===') or line.startswith('SENT:'):
        if line.startswith('==='):
            print(line)
        continue
    # Find all rbst-np-place-adp occurrences with their span
    for m in re.finditer(r'rbst-np-place-adp \S+ (\d+) (\d+) \((\d+ \S+)', line):
        span_from, span_to = m.group(1), m.group(2)
        daughter = m.group(3)
        # Extract the lex entry name
        lex_match = re.search(r'\d+ (\S+) \S+ ' + span_from + ' ' + span_to, line[m.start():m.start()+500])
        lex_name = lex_match.group(1) if lex_match else daughter
        print(f"  rbst[{span_from}-{span_to}] wraps {lex_name}")
