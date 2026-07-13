import json

with open('/tmp/causal_sample.json') as f:
    sample = json.load(f)

# Known lexicon entries (from previous lookup)
lex = {
    '估计': ('估计_v_1', 'v_s_le'),
    '扩散': ('扩散_v_1', 'v_-_le'),
    '停课': ('停课_v_1', 'v_-_le'),
    '为止': ('为止_p', 'p_loc_post_le'),
    '成年': ('成年_v_1', 'v_-_le'),
    '犹豫': ('犹豫_v_1', 'v_-_le'),
    '在此之前': ('在此之前_sc', 'conj_-_sub-pre_le'),
    '在场': ('在场_v_1', 'v_-_le'),
    '弥漫': ('弥漫_v_1', 'v_-_le'),
    '怪异': ('怪异_j_1', 'a_-_pred_le'),
    '艰难': ('艰难_j_1', 'a_-_pred_le'),
    '漠然': ('漠然_r_1', 'adv_-_vp-pre_le'),
    '贪婪': ('贪婪_j_1', 'a_-_pred_le'),
    '美观': ('美观_j_1', 'a_-_pred_le'),
    '身后': ('身后_n_loc', 'n-opt-rel-loc_le'),
    '保释': ('保释_n_1', 'n_-_le'),
    '防御': ('防御_v_1', 'v_np_le'),
    '小迪': ('小迪_n', 'n_-_pn_le'),
    '智能': ('智能_j_1', 'a_-_pred_le'),
    '缓解': ('缓解_v_1', 'v_np_le'),
    '好用': ('好用_j_1', 'a_-_pred_le'),
    '自愿': ('自愿_r_1', 'adv_-_vp-pre_le'),
    '闪亮': ('闪亮_j_1', 'a_-_pred_le'),
    '疑似': ('疑似_j_1', 'a_-_att_le'),
    '年老': ('年老_j_1', 'a_-_pred_le'),
    '橙色': ('橙色_j_1', 'a_-_pred_le'),
    '棕色': ('棕色_j_1', 'a_-_att_le'),
    '显赫': ('显赫_j_1', 'a_-_pred_le'),
    '预想': ('预想_v_1', 'v_s_le'),
    '订婚': ('订婚_v_1', 'v_-_le'),
    '咳嗽': ('咳嗽_v_1', 'v_-_le'),
    '身边': ('身边_n_loc', 'n-opt-rel-loc_le'),
    '扩建': ('扩建_v_1', 'v_np_le'),
    '单独': ('单独_r_1', 'adv_-_vp-pre_le'),
    '贬值': ('贬值_v_1', 'v_-_le'),
    '刑事': ('刑事_j_1', 'a_-_att_le'),
    '监管': ('监管_v_1', 'v_np_le'),
    '混乱': ('混乱_n_1', 'n_-_le'),
    '出行': ('出行_v_1', 'v_-_le'),
    '全球性': ('全球性_j_1', 'a_-_pred_le'),
    '醇厚': ('醇厚_j_1', 'a_-_pred_le'),
    '打电话': ('打电话_v_1', 'v_-_le'),
    '对视': ('对视_v_1', 'v_-_le'),
    '拍照': ('拍照_v_1', 'v_-_le'),
    '鲜艳': ('鲜艳_j_1', 'a_-_pred_le'),
    # Multi-generic entries
    '搅拌': ('搅拌_v_1', 'v_np_le'),
    '面团': ('面团_n_1', 'n_-_le'),
    '低沉': ('低沉_j_1', 'a_-_pred_le'),
    '厚重': ('厚重_j_1', 'a_-_pred_le'),
    '火星': ('火星_n_1', 'n_-_l_pn_le'),
    '启动': ('启动_v_1', 'v_np_le'),
    '推进': ('推进_v_1', 'v_np_le'),
    '复苏': ('复苏_n_1', 'n_-_le'),
    '重载': ('重载_j_1', 'a_-_att_le'),
    '州': ('州_n_1', 'n_-_le'),
    '发射': ('发射_v_1', 'v_np_le'),
    '升空': ('升空_v_1', 'v_-_le'),
    '射击': ('射击_n_1', 'n_-_le'),
    '冷漠': ('冷漠_j_1', 'a_-_pred_le'),
    '普通人': ('普通人_n_1', 'n_-_h_le'),
    '装有': ('装有_v_1', 'v_np_le'),
    '完好': ('完好_j_1', 'a_-_pred_le'),
    '检测': ('检测_v_1', 'v_np_le'),
    '余震': ('余震_n_1', 'n_-_le'),
    '实时': ('实时_j_1', 'a_-_att_le'),
    '监测': ('监测_v_1', 'v_np_le'),
    '电视剧': ('电视剧_n_1', 'n_-_le'),
    '高调': ('高调_r_1', 'adv_-_vp-pre_le'),
    '完结': ('完结_v_1', 'v_-_le'),
    '螳螂': ('螳螂_n_1', 'n_-_le'),
    '背后': ('背后_n_loc', 'n-opt-rel-loc_le'),
    '纵火': ('纵火_v_1', 'v_-_le'),
    '烧毁': ('烧毁_v_1', 'v_np_le'),
    '邮箱': ('邮箱_n_1', 'n_-_le'),
    '自豪': ('自豪_j_1', 'a_-_pred_le'),
    '备受': ('备受_r_1', 'adv_-_vp-pre_le'),
    '瞩目': ('瞩目_j_1', 'a_-_pred_le'),
    '氰化物': ('氰化物_n_1', 'n_-_le'),
    '中毒': ('中毒_v_1', 'v_-_le'),
    '当选': ('当选_v_1', 'v_-_le'),
    '政治局': ('政治局_n_1', 'n_-_le'),
    '常委': ('常委_n_1', 'n_-_h_le'),
    '总书记': ('总书记_n_1', 'n_-_h_le'),
    '搜索': ('搜索_v_1', 'v_np_le'),
    '爆炸物': ('爆炸物_n_1', 'n_-_le'),
    '软禁': ('软禁_n_1', 'n_-_le'),
    '跃升': ('跃升_v_1', 'v_-_le'),
    '漫不经心': ('漫不经心_r_1', 'adv_-_vp-pre_le'),
}

# Annotations for single-generic cases
# Format: (mechanism_confirmed, verdict, notes)
# verdict: 'a'=correct lost, 'b'=misparse, 'c'=undetermined
annotations = {
    38: ('Y', 'a', '据估计=according to estimates; 估计 is noun here; only verb entry blocks noun use'),
    516: ('Y', 'a', '的扩散=the spread; 扩散 is nominalized; only verb entry blocks'),
    608: ('Y', 'c', '学校停课后=after school suspended classes; intrans v_-_le exists but fails — feature-level mismatch with generic_vv'),
    1067: ('Y', 'b', '至今为止=until now; 为止 is postposition not verb; generic_vv was wrong'),
    1614: ('Y', 'c', '刚刚成年后=just after coming of age; intrans v_-_le exists but fails — feature-level'),
    1701: ('Y', 'c', '他犹豫=he hesitated; intrans v_-_le exists but fails — feature-level'),
    1756: ('Y', 'b', '而在此之前=and before this; 在此之前 is subordinator not verb; generic_vv was wrong'),
    1792: ('Y', 'c', '不在场证明=alibi; 在场 is quasi-adj/verb; intrans entry exists but context may need attributive'),
    1962: ('Y', 'c', '能量弥漫在...=energy pervades; intrans v_-_le exists but fails — feature-level'),
    2350: ('Y', 'a', '怪异声音=strange sound; 怪异 is attributive adj; only pred entry blocks att use'),
    2418: ('Y', 'a', '艰难谈判=difficult negotiations; attributive; only pred entry blocks'),
    2526: ('Y', 'a', '据估计=same as id=38; noun use blocked by verb entry'),
    2568: ('Y', 'c', '漠然地=indifferently; adverb entry exists; generic_va may have provided different features'),
    2771: ('Y', 'b', '贪婪又愚蠢的人=greedy and stupid person; 贪婪 is adj not verb; generic_vv was wrong'),
    2804: ('Y', 'c', '十分美观=very attractive; a_-_pred_le exists and should work — feature-level investigation needed'),
    2824: ('Y', 'c', '他身后=behind him; n-opt-rel-loc_le exists, same category — feature-level'),
    2980: ('Y', 'c', '研究估计=research estimates; v_s_le exists and should work in this context — investigation needed'),
    3061: ('Y', 'c', '不得保释=denied bail; n_-_le exists but context may need different noun type'),
    3612: ('Y', 'a', '除防御外=except defense; 防御 is noun; only verb entry blocks'),
    3790: ('Y', 'c', '小迪：=name in dialogue; n_-_pn_le exists, should work — feature-level'),
    4087: ('Y', 'a', '防御墙=defensive wall; 防御 is attributive; only verb entry blocks'),
    4611: ('Y', 'a', '人工智能=artificial intelligence; 智能 is noun; only adj entry blocks'),
    4669: ('Y', 'a', '有所缓解=some relief; 缓解 is nominalized; only verb entry blocks'),
    5092: ('Y', 'c', '又便宜又好用=both cheap and useful; a_-_pred_le exists, should work — feature-level'),
    5513: ('Y', 'c', '是自愿的=is voluntary; adverb entry may not work in predicative position'),
    5921: ('Y', 'c', '一样闪亮=shine like; a_-_pred_le exists, should work — feature-level'),
    6098: ('Y', 'b', '她疑似自杀=she is suspected of suicide; 疑似 is att-adj/adverb not trans verb; generic_vv was wrong'),
    6103: ('Y', 'a', '年老和疾病=old age and illness; 年老 is nominalized; only adj entry blocks'),
    6128: ('Y', 'a', '红色、黄色和橙色=red, yellow, orange; 橙色 is noun (color name); only adj entry blocks'),
    6134: ('Y', 'a', '黄色和橙色=yellow and orange; same as 6128'),
    6136: ('Y', 'a', '变成棕色=become brown; 棕色 is noun (color); only att-adj entry blocks'),
    6160: ('Y', 'a', '显赫家庭=prominent family; attributive; only pred entry blocks'),
    6278: ('Y', 'c', '比预想的大=bigger than expected; v_s_le exists, should work — investigation needed'),
    6494: ('Y', 'a', '对订婚=about the engagement; 订婚 is noun; only verb entry blocks'),
    6595: ('Y', 'c', '咳嗽了一声=coughed once; v_-_le exists, measure complement may need trans — feature-level'),
    6708: ('Y', 'c', '她身边=her side; n-opt-rel-loc_le exists — feature-level'),
    7024: ('Y', 'a', '扩建工程=expansion project; 扩建 is noun; only verb entry blocks'),
    7568: ('Y', 'c', '单独行动=act alone; adverb entry exists, should work as VP modifier — feature-level'),
    7860: ('Y', 'c', '单独行动=act alone; same as 7568'),
    8184: ('Y', 'c', '贬值超过2%=depreciated over 2%; v_-_le may not license 超过 complement — feature-level'),
    8579: ('Y', 'c', '刑事指控=criminal charges; att-adj entry exists, should work as modifier — feature-level'),
    8892: ('Y', 'a', '监管机构=regulatory body; 监管 is noun; only verb entry blocks'),
    8896: ('Y', 'a', '热闹又混乱=lively and chaotic; 混乱 is pred-adj; only noun entry blocks'),
    8927: ('Y', 'a', '出行=travel; noun use; only verb entry blocks'),
    9183: ('Y', 'c', '全球性的=global; att entry exists as 全球性_j_2, should work — investigation needed'),
    9304: ('Y', 'c', '浓郁醇厚=rich and mellow; a_-_pred_le exists, should work — feature-level'),
    9351: ('Y', 'c', '打电话给=called; v_-_le exists, 给 may need trans verb — feature-level'),
    9439: ('Y', 'c', '对视了一秒=looked at each other for a second; v_-_le may not license measure complement'),
    9586: ('Y', 'c', '被拍照=be photographed; v_-_le may not license passive — feature-level'),
    9708: ('Y', 'c', '色彩鲜艳=colorful; a_-_pred_le exists, should work — feature-level'),
}

# Count verdicts
counts = {'a': 0, 'b': 0, 'c': 0}
for sid in sorted(annotations.keys()):
    mc, v, notes = annotations[sid]
    counts[v] += 1

print("=== SINGLE-GENERIC CASES: ANNOTATED TABLE ===\n")
print(f"{'ID':>5} | {'Token':8} | {'Generic':22} | {'Blocking':20} | {'Type':16} | {'Mech':4} | {'Verd':4} | Notes")
print("-" * 160)

for c in sample:
    if c['n_generics'] != 1:
        continue
    sid = c['sid']
    gtype, surface = c['generics'][0]
    entry_info = lex.get(surface, ('?', '?'))
    ann = annotations.get(sid, ('?', '?', ''))
    mc, v, notes = ann
    print(f"{sid:>5} | {surface:8} | {gtype:22} | {entry_info[0]:20} | {entry_info[1]:16} | {mc:4} | ({v})  | {notes[:80]}")

print(f"\n=== VERDICTS (50 single-generic) ===")
print(f"(a) Correct parse lost, fix needed: {counts['a']}")
print(f"(b) Misparse / generic luck, loss correct: {counts['b']}")
print(f"(c) Undetermined — feature-level investigation needed: {counts['c']}")
print(f"Mechanism confirmed (Y) for all: {all(annotations[sid][0] == 'Y' for sid in annotations)}")
