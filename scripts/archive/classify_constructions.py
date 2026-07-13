import subprocess, re, sys, json

ace = 'ace/target/release/ace'
grammar = 'zhs.image'

# Each n_-_le entry with its first recovering sentence (raw)
entries = [
    ("估计", 38, "据估计，十月份的失业率可能会下降 5 ％ 左右。"),
    ("扩散", 516, "工作人员周日试图控制原油在受保护湿地的扩散。"),
    ("身后", 2824, "他身后留下妻子、两个 儿子和四个孙子。"),
    ("防御", 3612, "除防御外，它还兼具边控、贸易和移民管理功能。"),
    ("智能", 752, "这款智能手机采用 6.9 英寸、四边等宽的可折叠显示屏。"),
    ("缓解", 4669, "预计下 周末气温将有所缓解，并且可能会下雨。"),
    ("年老", 6103, "在琼瑶的最后一条 Facebook 消息和告别视频中，她表示选择以"翩然离开"的方式结束生命，避免年老和疾病带来的痛苦。"),
    ("橙色", 1936, "他们在一个早晨出发，太阳刚刚从地平线上 升起，给这群年轻的冒险家投去了一层柔和的橙色光芒。"),
    ("棕色", 6136, "最后，叶子会变成棕色，然后掉到地上。"),
    ("订婚", 6494, "两人的家人对订婚都感到很高兴。"),
    ("扩建", 7024, "这些工人正在进行一条公路的扩建工程。"),
    ("刑事", 8579, "目前尚未有任何刑事指控。"),
    ("监管", 2915, "Kenya 内政部长呼吁对所有宗教机构进行更严格的监管。"),
    ("出行", 8927, "当地官员呼吁居民尽量避免不必要的出行，关注最新天气预警。"),
]

# Segment all
for surface, sid, raw in entries:
    proc = subprocess.run(['python3.11', 'scripts/segment.py'],
                         input=raw+'\n', capture_output=True, text=True)
    seg = proc.stdout.strip()
    
    # Split on punct 
    SPLIT_PUNCT = set('。！？；，.!?;')
    tokens = seg.split()
    chunks = []
    current = []
    for tok in tokens:
        current.append(tok)
        if tok in SPLIT_PUNCT:
            chunks.append(' '.join(current))
            current = []
    if current:
        chunks.append(' '.join(current))
    
    # Find which chunk contains the surface form
    target_chunks = [(i, c) for i, c in enumerate(chunks) if surface in c]
    
    print(f"=== {surface} (sid={sid}) ===")
    print(f"raw: {raw}")
    
    for ci, chunk in target_chunks:
        # Parse with plain text to get readable derivation 
        proc = subprocess.run([ace, '-g', grammar, '-1'],
                             input=chunk+'\n', capture_output=True, text=True)
        result = proc.stdout.strip()
        
        # Find the entry name used for our surface form in the derivation
        # Look for the _n_1 entry or any entry for this surface
        tree_lines = [l for l in result.split('\n') if l.strip() and not l.startswith('SENT:') and not l.startswith('NOTE:')]
        
        if tree_lines:
            deriv = tree_lines[0]
            # Find the entry for our surface
            # Pattern: entry_name score from to ("surface" ...)
            entry_match = re.findall(rf'\d+ ({re.escape(surface)}\S*) [\d.]+ \d+ \d+ \(\"{re.escape(surface)}\"', deriv)
            
            # Also find what rule is directly above our entry
            # Look for pattern: (rule_id rule_name score from to (... entry_name ...))
            # Simplified: find the immediate parent of our entry
            print(f"  chunk {ci}: {chunk}")
            print(f"  entry used: {entry_match}")
            
            # Extract a readable tree showing 3 levels around our entry
            # Find position of our surface in the derivation
            pos = deriv.find(f'"{surface}"')
            if pos > 0:
                # Go back to find parent rules
                context = deriv[max(0,pos-200):pos+50]
                # Extract rule names from context
                rules_near = re.findall(r'\(\d+ ([\w-]+) [\d.]+ \d+ \d+', context)
                print(f"  parent rules: {rules_near[-3:] if len(rules_near) >= 3 else rules_near}")
        else:
            print(f"  chunk {ci}: NO PARSE — {chunk}")
    print()
