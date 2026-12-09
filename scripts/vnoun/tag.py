import spacy, json, sys
from spacy.tokens import Doc
nlp = spacy.load("zh_core_web_trf")
import os
S = os.path.dirname(os.path.abspath(__file__)) + '/'
D = os.environ.get('VNOUN_WORK', os.path.expanduser('~/Desktop/workspace/vnoun')) + '/'  # data: lex.json, mine.json, corpus.tags.jsonl
CORPUS = os.environ.get('VNOUN_CORPUS', os.path.expanduser('~/Desktop/Projects/GrammarRuleGen/test_sentences_spacy.txt'))
os.makedirs(D, exist_ok=True)

lines=[l.split() for l in open(CORPUS,encoding='utf-8')]
docs=[Doc(nlp.vocab, words=w) if w else Doc(nlp.vocab, words=['。']) for w in lines]
with open(D+'corpus.tags.jsonl','w',encoding='utf-8') as f:
    for d in nlp.pipe(docs, batch_size=32):
        f.write(json.dumps([[t.text,t.tag_,t.dep_,t.head.i] for t in d],ensure_ascii=False)+'\n')
print('done')
