import subprocess, spacy, re, sys

nlp = spacy.load("zh_core_web_trf")
grammar = "/tmp/zhs_678a813.image"
ace = "../../../ace/target/release/ace"

# The failing chunks for each loss sentence
loss_chunks = {
    10: "包括 在 泰国 与 缅甸 、 柬埔寨 的 边境 设立 协调 中心",
    262: "其中 Rafflesia arnoldii 能 产生 地球 上 最 大 的 单朵 花",
    336: None,  # need to find the right chunk
    387: "其中 许多 是 学生",
}

# For s336, let me find the actual failing chunk by testing both
s336_chunks = [
    "年 仅 30 岁 的 以 极限 运动 闻名 的 法国 冒险家 Rem i Lucidi ( 又 名 Rem i Enigma)",
    "在 香港 从 一 座 68 层 的 摩天 大楼 坠落 身亡"
]

for idx, chunk in [(10, loss_chunks[10]), (262, loss_chunks[262]), (387, loss_chunks[387])]:
    unseg = chunk.replace(' ', '')
    doc = nlp(unseg)
    
    repp = subprocess.run([ace, '-Ev', '-g', grammar], input=chunk, capture_output=True, text=True, errors='replace')
    repp_tokens = []
    for tok_str in repp.stdout.strip().split():
        m2 = re.match(r'(.+)<(\d+):(\d+)>', tok_str)
        if m2:
            repp_tokens.append((m2.group(1), int(m2.group(2)), int(m2.group(3))))
    
    yy_parts = []
    for i, (form, start, end) in enumerate(repp_tokens):
        pos = 'X'
        for t in doc:
            if t.idx >= start and t.idx < end:
                pos = t.pos_
                break
            elif t.idx <= start and t.idx + len(t.text) > start:
                pos = t.pos_
                break
        yy_parts.append(f'({i}, {i}, {i+1}, 1, "{form}" "{pos}", 0, "null")')
    
    yy_str = ' '.join(yy_parts)
    proc = subprocess.run([ace, '-g', grammar, '-yy', '-n50', '--timeout', '30'],
                         input=yy_str, capture_output=True, text=True, errors='replace')
    
    readings = [r for r in proc.stdout.strip().split('\n') 
                if r.strip() and not r.startswith('NOTE:') and not r.startswith('SENT:') and not r.startswith('[')]
    total_r = len(readings)
    rbst_r = sum(1 for r in readings if 'rbst-np-place-adp' in r)
    
    print(f's{idx}: {rbst_r}/{total_r} readings use rbst {"[ALL]" if rbst_r == total_r and total_r > 0 else ""} on 678a813')

# s336: test both chunks
for ci, chunk in enumerate(s336_chunks):
    unseg = chunk.replace(' ', '')
    doc = nlp(unseg)
    
    repp = subprocess.run([ace, '-Ev', '-g', grammar], input=chunk, capture_output=True, text=True, errors='replace')
    repp_tokens = []
    for tok_str in repp.stdout.strip().split():
        m2 = re.match(r'(.+)<(\d+):(\d+)>', tok_str)
        if m2:
            repp_tokens.append((m2.group(1), int(m2.group(2)), int(m2.group(3))))
    
    if not repp_tokens:
        print(f's336 chunk{ci}: no REPP tokens')
        continue
    
    yy_parts = []
    for i, (form, start, end) in enumerate(repp_tokens):
        pos = 'X'
        for t in doc:
            if t.idx >= start and t.idx < end:
                pos = t.pos_
                break
            elif t.idx <= start and t.idx + len(t.text) > start:
                pos = t.pos_
                break
        yy_parts.append(f'({i}, {i}, {i+1}, 1, "{form}" "{pos}", 0, "null")')
    
    yy_str = ' '.join(yy_parts)
    proc = subprocess.run([ace, '-g', grammar, '-yy', '-n50', '--timeout', '30'],
                         input=yy_str, capture_output=True, text=True, errors='replace')
    
    readings = [r for r in proc.stdout.strip().split('\n')
                if r.strip() and not r.startswith('NOTE:') and not r.startswith('SENT:') and not r.startswith('[')]
    total_r = len(readings)
    rbst_r = sum(1 for r in readings if 'rbst-np-place-adp' in r)
    
    print(f's336 chunk{ci}: {rbst_r}/{total_r} readings use rbst {"[ALL]" if rbst_r == total_r and total_r > 0 else ""} on 678a813')
