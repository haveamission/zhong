import subprocess, re, json

gains_to_check = [
    (38, "据估计，十月份的失业率可能会下降 5 ％ 左右。", "估计_n_1"),
    (516, "工作人员周日试图控制原油在受保护湿地的扩散。", "扩散_n_1"),
    (752, "这款智能手机采用 6.9 英寸、四边等宽的可折叠显示屏。", "智能_n_1"),
    (2350, "勇往直前，寻找着怪异声音的来源。", "怪异_j_2"),
    (2418, "经过数月的艰难谈判，人类和动物王国终于签署了条约，而战争也得以避免。", "艰难_j_2"),
    (6160, "Mangione 毕业于宾夕法尼亚大学，来自一个显赫家庭。", "显赫_j_2"),
    (6494, "两人的家人对订婚都感到很高兴。", "订婚_n_1"),
    (6595, "对方咳嗽了一 声，站起来慢慢走到窗前。", "咳嗽_v_2"),
    (8579, "目前尚未有任何刑事指控。", "刑事_n_1"),
    (3061, "目前 Kandula 被拘留，不得保释。", "保释_v_1"),
]

for sid, sent, entry in gains_to_check:
    # Segment first
    proc = subprocess.run(['python3.11', 'scripts/segment.py'],
                         input=sent+'\n', capture_output=True, text=True)
    seg = proc.stdout.strip()
    
    # Parse with batch image
    proc = subprocess.run(
        ['ace/target/release/ace', '-g', 'zhs.image', '-1'],
        input=seg+'\n', capture_output=True, text=True
    )
    lines = [l for l in proc.stdout.strip().split('\n') if l.startswith('(')]
    
    print(f"=== sid={sid} [{entry}] ===")
    print(f"seg: {seg}")
    for l in lines[:3]:
        # Extract just the top-level structure
        print(f"  {l[:300]}")
    print()
