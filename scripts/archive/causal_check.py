import json, re, subprocess

# Load sample
with open('/tmp/causal_sample.json') as f:
    sample = json.load(f)

# Extract unique surface forms from generics
surfaces = set()
for c in sample:
    for entry, surface in c['generics']:
        surfaces.add(surface)

print(f"Unique generic surface forms in sample: {len(surfaces)}")

# Search lexicon-new-confident.tdl for explicit entries matching these surfaces
LEX_FILE = '/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/cmn/zhs/lexicon-new-confident.tdl'
LEX_CORE = '/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/cmn/zhs/lexicon-core.tdl'
LEX_MAIN = '/Users/andy/Desktop/Projects/GrammarRuleGen/zhong/cmn/zhs/lexicon.tdl'

def find_entries(surface, files):
    """Find all lexical entries for a surface form across lexicon files."""
    results = []
    for filepath in files:
        with open(filepath) as f:
            content = f.read()
        # Pattern: entry_name := type & [ STEM < "surface" > ].
        # or just STEM < "surface" >
        pattern = re.compile(
            r'^(\S+)\s*:=\s*(\S+).*?STEM\s*<\s*"' + re.escape(surface) + r'"',
            re.MULTILINE | re.DOTALL
        )
        for m in pattern.finditer(content):
            results.append((m.group(1), m.group(2), filepath.split('/')[-1]))
    return results

lex_files = [LEX_FILE, LEX_CORE, LEX_MAIN]

# Check each surface form
print("\n=== LEXICON LOOKUP ===")
for surface in sorted(surfaces):
    if len(surface) <= 1 and not re.match(r'[\u4e00-\u9fff]', surface):
        continue  # Skip single punctuation/letters
    entries = find_entries(surface, lex_files)
    if entries:
        for ename, etype, src in entries:
            print(f'  "{surface}": {ename} := {etype} [{src}]')
    else:
        print(f'  "{surface}": NO ENTRY FOUND')
