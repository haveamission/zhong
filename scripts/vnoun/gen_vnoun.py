"""gen_vnoun.py <zhs dir> [share]: write <zhs dir>/lex-vnoun.tdl, the verb entries in the class of verbs used as nouns.
Order (data in $VNOUN_WORK): lexparse.py <zhs dir> $VNOUN_WORK/lex.json; python3.11 tag.py (spaCy tags of the corpus);
mine.py (noun contexts per verb); gen_vnoun.py <zhs dir> (uses klass.py)."""
import json, os, sys, datetime
S = os.path.dirname(os.path.abspath(__file__)) + '/'
D = os.environ.get('VNOUN_WORK', os.path.expanduser('~/Desktop/workspace/vnoun')) + '/'  # data: lex.json, mine.json, corpus.tags.jsonl
CORPUS = os.environ.get('VNOUN_CORPUS', os.path.expanduser('~/Desktop/Projects/GrammarRuleGen/test_sentences_spacy.txt'))
os.makedirs(D, exist_ok=True)
Z = sys.argv[1]
sys.argv = [sys.argv[0]] + sys.argv[2:]
import importlib.util
spec = importlib.util.spec_from_file_location('k', S + 'klass.py'); k = importlib.util.module_from_spec(spec); spec.loader.exec_module(k)
os.system(f'python3 {S}lexparse.py {Z} {D}lex.json > /dev/null')
lex = json.load(open(D + 'lex.json', encoding='utf-8'))
ents = [e for e in lex if e['type'].startswith('v_') and e['stem'] in k.members]
HDR = f''';;; -*- Mode: TDL; Coding: utf-8 -*-
;;; Verbs used as nouns (Zhu Dexi's 名动词), generated {datetime.date.today()} by
;;; scripts/vnoun (tag.py, mine.py, klass.py, gen_vnoun.py) from the corpus test_sentences_spacy.txt (9,752 sentences).
;;; Each line marks one verb entry [VNOUN +] (see VNOUN in cmn/cmn.tdl). The nominalization
;;; rules give such a verb a noun that may stand in every nominal position: the head of a
;;; compound after a noun (环境 保护), the first member of a compound (调查 结果), the object of
;;; a verb (进行 调查, 受到 批评), after a classifier (此 次 袭击). A verb not listed here is used
;;; as a noun only where a 的 phrase or a determiner or classifier marks it (他 的 到来, 该
;;; 法律 的 实施; Yip & Rimmington 2004, 5.1), and not as a member of a compound (lfr.tdl,
;;; nominalized_v+not_vnoun_*).
;;; A verb stem of two or more characters is listed if, among its corpus tokens, at least
;;; {k.SHARE:.0%} are in a noun context: tagged NN by spaCy zh_core_web_trf (CTB tags), the object
;;; of 进行 / 加以 / 予以 / 给予 / 作出 / 做出 / 展开 / 受到 / 遭到, or after a numeral or
;;; determiner + 次 / 种 / 项 / 个 / 场 / 轮 / 番 / 系列 / 波 / 起 / 例. 的 + verb does not count.
;;; A verb rare in the corpus is also listed if the jieba dictionary (its tags are those of the
;;; PKU-annotated People's Daily corpus) tags it vn, 名动词; not if the corpus has 20 or more
;;; tokens of it and under {k.SHARE:.0%} in a noun context (有关, 预计).
;;; The comment on each line gives: corpus tokens; NN tags; light-verb objects; after a
;;; classifier; "jieba vn" where that is the source.
;;; A new verb gets the property by a line here (with its evidence), or by rerunning the script.
;;; {len(set(e["stem"] for e in ents))} stems, {len(ents)} entries.

'''
with open(os.path.join(Z, 'lex-vnoun.tdl'), 'w', encoding='utf-8') as f:
    f.write(HDR)
    for e in sorted(ents, key=lambda e: (e['stem'], e['name'])):
        c = k.members[e['stem']]
        src = '; jieba vn' if c.get('jieba_vn') else ''
        f.write(f"{e['name']} :+ [ VNOUN + ].   ; {c['tok']} tok; NN {c.get('nn_tag',0)}; light {c.get('light',0)}; cls {c.get('num',0)}{src}\n")
print('wrote', len(ents), 'entries')
