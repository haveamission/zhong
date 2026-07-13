import json

f_path = "/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/data/reference-runs/results_f06eb12.jsonl"
d_path = "/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/data/reference-runs/results_d6713b1.jsonl"

def load(path):
    data = {}
    with open(path) as f:
        for line in f:
            if line.strip():
                rec = json.loads(line)
                data[rec['id']] = rec
    return data

f_data = load(f_path)
d_data = load(d_path)

# Find partial regression sentences
partial_reg = []
for sid, f_rec in f_data.items():
    if f_rec['outcome'] != 'PARSED':
        continue
    d_rec = d_data.get(sid)
    if not d_rec or d_rec['outcome'] != 'NO-PARSE':
        continue
    deriv = f_rec.get('derivation') or ''
    if 'rbst-np-place-adp' in deriv:
        continue
    if (d_rec.get('chunks_parsed') or 0) > 0:
        partial_reg.append(sid)

print(f"Found {len(partial_reg)} partial regression sentences\n")

same_count = 0
diff_count = 0
diff_details = []
text_seg_diffs = 0
text_seg_diff_ids = []
chunk_text_diffs = 0
chunk_text_diff_ids = []

for sid in sorted(partial_reg):
    f_rec = f_data[sid]
    d_rec = d_data[sid]

    f_chunks = f_rec['chunks']
    d_chunks = d_rec['chunks']

    if f_chunks == d_chunks:
        same_count += 1
    else:
        diff_count += 1
        diff_details.append((sid, f_chunks, d_chunks))

    if f_rec.get('text_seg') != d_rec.get('text_seg'):
        text_seg_diffs += 1
        text_seg_diff_ids.append(sid)

    f_texts = [c['chunk'] for c in (f_rec.get('chunk_detail') or [])]
    d_texts = [c['chunk'] for c in (d_rec.get('chunk_detail') or [])]
    if f_texts != d_texts:
        chunk_text_diffs += 1
        chunk_text_diff_ids.append(sid)

print(f"=== Chunk Count Comparison ===")
print(f"Identical chunk counts: {same_count}")
print(f"Different chunk counts: {diff_count}")
print()
print(f"=== text_seg Comparison ===")
print(f"text_seg identical: {len(partial_reg) - text_seg_diffs} / {len(partial_reg)}")
print(f"text_seg differs: {text_seg_diffs}")
if text_seg_diff_ids:
    print(f"  IDs with text_seg diff: {text_seg_diff_ids}")
print()
print(f"=== Chunk Text Comparison ===")
print(f"Chunk texts identical: {len(partial_reg) - chunk_text_diffs} / {len(partial_reg)}")
print(f"Chunk texts differ: {chunk_text_diffs}")
if chunk_text_diff_ids:
    print(f"  IDs with chunk text diff: {chunk_text_diff_ids}")

if diff_details:
    print(f"\n=== Sentences with Different Chunk Counts ===")
    print(f"{'ID':>6}  f06eb12  d6713b1  diff")
    for sid, fc, dc in diff_details:
        print(f"{sid:>6}  {fc:>7}  {dc:>7}  {dc-fc:+d}")
        f_texts = [c['chunk'] for c in (f_data[sid].get('chunk_detail') or [])]
        d_texts = [c['chunk'] for c in (d_data[sid].get('chunk_detail') or [])]
        print(f"        f chunks: {f_texts}")
        print(f"        d chunks: {d_texts}")
