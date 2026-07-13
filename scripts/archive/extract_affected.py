import json, sys

indices = json.loads(open('/tmp/affected_indices.json').read())
indices_set = set(indices)

corpus_path = sys.argv[1]
out_path = sys.argv[2]

with open(corpus_path) as f, open(out_path, 'w') as out:
    for i, line in enumerate(f):
        if i in indices_set:
            rec = json.loads(line.strip())
            out.write(f"{rec['sentence']}\n")

print(f"Extracted {len(indices)} sentences to {out_path}")
