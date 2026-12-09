"""klass.py [share]: the evidence-based class of verbs used as nouns (Zhu Dexi's 名动词).
A verb stem of two or more characters is in the class if, in the 9,752-sentence corpus, the noun-test contexts
(spaCy zh_core_web_trf tags the word NN; it is the object of 进行/加以/予以/给予/作出/做出/展开/受到/遭到;
a numeral or determiner + 次/种/项/个/场/轮/番/系列/波/起/例 precedes it) together make up at least SHARE of its
tokens (default 0.03). 的 + verb is not counted: after 的 any verb is used as a noun (Y&R 5.1)."""
import json, os, sys, collections
S = os.path.dirname(os.path.abspath(__file__)) + '/'
D = os.environ.get('VNOUN_WORK', os.path.expanduser('~/Desktop/workspace/vnoun')) + '/'  # data: lex.json, mine.json, corpus.tags.jsonl
CORPUS = os.environ.get('VNOUN_CORPUS', os.path.expanduser('~/Desktop/Projects/GrammarRuleGen/test_sentences_spacy.txt'))
os.makedirs(D, exist_ok=True)
SHARE = float(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1][0].isdigit() else 0.03
M = json.load(open(D + 'mine.json', encoding='utf-8'))
def ev(c): return c.get('nn_tag', 0) + c.get('light', 0) + c.get('num', 0)
members = {w: c for w, c in M.items() if len(w) >= 2 and ev(c) >= 1 and ev(c) / c['tok'] >= SHARE}
# second source: the jieba dictionary's part-of-speech tag vn (名动词, the PKU tag set of the People's Daily corpus),
# unless the corpus has 20 or more tokens of the verb and under SHARE of them in a noun context
JIEBA = '/opt/homebrew/lib/python3.11/site-packages/jieba/dict.txt'
if os.path.exists(JIEBA):
    for l in open(JIEBA, encoding='utf-8'):
        w, f, t = l.split()
        if t != 'vn' or len(w) < 2 or w in members: continue
        c = M.get(w, {'tok': 0})
        if c['tok'] >= 20 and ev(c) / c['tok'] < SHARE: continue
        members[w] = dict(c, jieba_vn=1)
if __name__ == '__main__':
    lex = json.load(open(D + 'lex.json', encoding='utf-8'))
    vst = {e['stem'] for e in lex if e['type'].startswith('v_') and e['stem']}
    print('verb stems', len(vst), 'of 2+ chars', sum(len(s) >= 2 for s in vst), 'seen in corpus (2+)', sum(len(w) >= 2 for w in M))
    print('class size (stems)', len(members), 'entries', sum(1 for e in lex if e['type'].startswith('v_') and e['stem'] in members))
    rows = sorted(members.items(), key=lambda kv: -kv[1]['tok'])
    print('60 examples:', ' '.join(f"{w}({ev(c)}/{c['tok']})" for w, c in rows[:60]))
    out = sorted(((c['tok'], w, c) for w, c in M.items() if len(w) >= 2 and w not in members), reverse=True)
    print('60 most frequent outside:', ' '.join(f"{w}({ev(c)}/{t})" for t, w, c in out[:60]))
    print('outside with some evidence but under the share:', ' '.join(f"{w}({ev(c)}/{t})" for t, w, c in out if ev(c) > 0))
