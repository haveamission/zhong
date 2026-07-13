import re, sys

def parse_tsv(path):
    results = {}
    for line in open(path):
        m_sent = re.search(r'\((\d+)\)', line)
        m_read = re.search(r'\(:readings \. (\d+)\)', line)
        if m_sent and m_read:
            results[int(m_sent.group(1))] = int(m_read.group(1))
    return results

old = parse_tsv(sys.argv[1])
new = parse_tsv(sys.argv[2])

old_parsed = {s for s, r in old.items() if r > 0}
new_parsed = {s for s, r in new.items() if r > 0}

gained = sorted(new_parsed - old_parsed)
lost = sorted(old_parsed - new_parsed)

print(f"Old: {len(old_parsed)}/{len(old)}  New: {len(new_parsed)}/{len(new)}")
print(f"Gained: {len(gained)} — {['s'+str(s) for s in gained]}")
print(f"Lost: {len(lost)} — {['s'+str(s) for s in lost]}")
