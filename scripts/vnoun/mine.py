"""mine.py: unambiguous nominal contexts of every verb stem of the lexicon in the full corpus.
Contexts (token-level, corpus segmented by spaCy):
  de     的 V  followed by clause end (punctuation / end) or by a predicate opener (adverb, modal, copula, preposition)
  light  进行/加以/予以/受到/给予/作出/做出/展开/遭到 (+ 了) V   followed by clause end, 的-less noun or predicate opener
  num    (numeral|一|这|那|此|该|每|本|首|多|几) (次|种|项|个|场|轮|番|系列) V
  dui    对 ... 的 V  (subset of de-type: 对 earlier in the same clause, before 的)
  nn_tag spaCy (zh_core_web_trf, CTB tags) tags the word NN (if corpus.tags.jsonl exists)
  vv_tag ... tags it VV
Writes mine.json: {stem: {ctx: count, ..., ex: {ctx: example}}}"""
import json, re, collections, os
S = os.path.dirname(os.path.abspath(__file__)) + '/'
D = os.environ.get('VNOUN_WORK', os.path.expanduser('~/Desktop/workspace/vnoun')) + '/'  # data: lex.json, mine.json, corpus.tags.jsonl
CORPUS = os.environ.get('VNOUN_CORPUS', os.path.expanduser('~/Desktop/Projects/GrammarRuleGen/test_sentences_spacy.txt'))
os.makedirs(D, exist_ok=True)
lex = json.load(open(D + 'lex.json', encoding='utf-8'))
vstems = {e['stem'] for e in lex if e['type'].startswith('v_') and e['stem']}
PUNCT = set('。，！？；、：,.!?;:“”"\'（）()《》—…') | {'——', '……'}
PRED = set('是 很 也 都 不 没 没有 已经 已 将 会 能 可以 就 还 才 又 正在 被 让 使 给 对 在 于 将会 应该 需要 必须 得到 有 成为 越来 更 最 非常 十分 也是 仍 仍然 一直 并 而 等 和 与 及 以及 、'.split())
LIGHT = set('进行 加以 予以 受到 给予 作出 做出 展开 遭到'.split())
DET = set('一 这 那 此 该 每 本 首 多 几 两 三 四 五 六 七 八 九 十 这些 那些 某 各 上 下 前 后'.split())
CLS = set('次 种 项 个 场 轮 番 系列 波 起 例'.split())
NUMRE = re.compile(r'^[0-9０-９一二三四五六七八九十百千万两几]+$')
tags = None
if os.path.exists(D + 'corpus.tags.jsonl'):
    tags = [json.loads(l) for l in open(D + 'corpus.tags.jsonl', encoding='utf-8')]
C = collections.defaultdict(collections.Counter)
EX = collections.defaultdict(dict)
lines = [l.split() for l in open(CORPUS, encoding='utf-8')]
def end_or_pred(toks, j):
    return j >= len(toks) or toks[j] in PUNCT or toks[j] in PRED
for si, t in enumerate(lines):
    for i, w in enumerate(t):
        if w not in vstems:
            continue
        C[w]['tok'] += 1
        def add(ctx):
            C[w][ctx] += 1
            EX[w].setdefault(ctx, ' '.join(t[max(0, i - 5): i + 4]))
        if i > 0 and t[i - 1] == '的' and end_or_pred(t, i + 1):
            add('de')
            # 对 before 的 in the same clause
            k = i - 2
            while k >= 0 and t[k] not in PUNCT:
                if t[k] == '对':
                    add('dui'); break
                k -= 1
        p = i - 1
        if p >= 0 and t[p] == '了':
            p -= 1
        if p >= 0 and t[p] in LIGHT and p != i - 1 or (i > 0 and t[i - 1] in LIGHT):
            add('light')
        if i >= 2 and t[i - 1] in CLS and (t[i - 2] in DET or NUMRE.match(t[i - 2])):
            add('num')
        if tags and si < len(tags) and len(tags[si]) == len(t):
            tg = tags[si][i][1]
            if tg == 'NN':
                add('nn_tag')
            elif tg == 'VV':
                C[w]['vv_tag'] += 1
json.dump({w: dict(C[w], ex=EX[w]) for w in C}, open(D + 'mine.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('verb stems', len(vstems), 'seen in corpus', len(C), 'tags', bool(tags))
