#!/usr/bin/env python3
"""Compare two yy_batch2.py TSV outputs sentence-by-sentence.

Reports: gained parses, lost parses, pedge deltas, reading changes.
"""
import re
import sys

def parse_tsv(filepath):
    results = {}
    with open(filepath) as f:
        for line in f:
            m = re.match(r'\((\d+)\) \(:readings \. (\d+)\) \(:pedges \. (\d+)\)', line)
            if m:
                idx = int(m.group(1))
                readings = int(m.group(2))
                pedges = int(m.group(3))
                pm = re.search(r'\(:p-input \. \\"(.+?)\\"\)', line)
                text = pm.group(1) if pm else ""
                results[idx] = (readings, pedges, text)
    return results

def main():
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} baseline.tsv feature.tsv")
        sys.exit(1)

    base = parse_tsv(sys.argv[1])
    feat = parse_tsv(sys.argv[2])

    all_indices = sorted(set(base.keys()) | set(feat.keys()))

    base_parsed = sum(1 for i in all_indices if base.get(i, (0,0,""))[0] > 0)
    feat_parsed = sum(1 for i in all_indices if feat.get(i, (0,0,""))[0] > 0)

    gained = []
    lost = []
    pedge_changed = []

    for i in all_indices:
        br, bp, bt = base.get(i, (0, 0, ""))
        fr, fp, ft = feat.get(i, (0, 0, ""))
        text = bt or ft

        if br == 0 and fr > 0:
            gained.append((i, fp, text))
        elif br > 0 and fr == 0:
            lost.append((i, bp, fp, text))

        if bp != fp:
            pedge_changed.append((i, bp, fp, fp - bp, br, fr, text))

    print(f"=== 500-Sample Diff ===")
    print(f"Baseline: {base_parsed}/{len(all_indices)} parsed")
    print(f"Feature:  {feat_parsed}/{len(all_indices)} parsed")
    print(f"Delta:    {feat_parsed - base_parsed:+d} sentences")
    print()

    print(f"=== Gained Parses ({len(gained)}) ===")
    for i, pe, text in gained:
        print(f"  [{i}] pe={pe} | {text[:80]}")
    print()

    print(f"=== Lost Parses ({len(lost)}) ===")
    for i, bpe, fpe, text in lost:
        print(f"  [{i}] pe={bpe}→{fpe} | {text[:80]}")
    print()

    print(f"=== Pedge Changes ({len(pedge_changed)}) ===")
    increases = [(i, bp, fp, d, br, fr, t) for i, bp, fp, d, br, fr, t in pedge_changed if d > 0]
    decreases = [(i, bp, fp, d, br, fr, t) for i, bp, fp, d, br, fr, t in pedge_changed if d < 0]

    print(f"  Increases: {len(increases)}")
    for i, bp, fp, d, br, fr, t in sorted(increases, key=lambda x: -x[3])[:30]:
        print(f"    [{i}] pe={bp}→{fp} ({d:+d}, {100*d/bp:+.1f}%) r={br}→{fr} | {t[:60]}")

    print(f"  Decreases: {len(decreases)}")
    for i, bp, fp, d, br, fr, t in sorted(decreases, key=lambda x: x[3])[:30]:
        print(f"    [{i}] pe={bp}→{fp} ({d:+d}, {100*d/bp:+.1f}%) r={br}→{fr} | {t[:60]}")

    print()
    total_pe_base = sum(base.get(i, (0,0,""))[1] for i in all_indices)
    total_pe_feat = sum(feat.get(i, (0,0,""))[1] for i in all_indices)
    print(f"Total pedges: {total_pe_base} → {total_pe_feat} ({total_pe_feat - total_pe_base:+d})")

    # Summary stats for pedge changes on sentences that parsed in both
    both_parsed = [(i, base[i][1], feat[i][1]) for i in all_indices
                   if base.get(i, (0,0,""))[0] > 0 and feat.get(i, (0,0,""))[0] > 0]
    if both_parsed:
        pe_deltas = [fp - bp for _, bp, fp in both_parsed]
        print(f"\nAmong {len(both_parsed)} sentences parsed in both:")
        print(f"  Mean pedge delta: {sum(pe_deltas)/len(pe_deltas):+.1f}")
        print(f"  Median pedge delta: {sorted(pe_deltas)[len(pe_deltas)//2]:+d}")
        print(f"  Max increase: {max(pe_deltas):+d}")
        print(f"  Max decrease: {min(pe_deltas):+d}")
        unchanged = sum(1 for d in pe_deltas if d == 0)
        print(f"  Unchanged: {unchanged}/{len(both_parsed)}")

if __name__ == '__main__':
    main()
