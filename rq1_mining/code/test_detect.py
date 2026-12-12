"""Synthetic positive/negative cases for each detector. Run: python test_detect.py"""
import detect as D

CASES = [
    ('D1', True, ["from gensim.models import LdaModel", "for i in range(5):\n    print(model.show_topic(i+1))"]),
    ('D1', True, ["from bertopic import BERTopic", "tm.get_topic(k - 1)"]),
    ('D1', False, ["from bertopic import BERTopic", "tm.get_topic(k)"]),
    ('D2', True, ["from sklearn.feature_extraction.text import CountVectorizer\ncv = CountVectorizer(max_features=1000)\nX = cv.fit_transform(docs)",
                  "tf = X.toarray()\nrel = tf / tf.sum(axis=1, keepdims=True)"]),
    ('D2', True, ["cv = CountVectorizer(max_features=500)\nX = cv.fit_transform(docs)\ntotal = X.sum()", "freq = X.sum(axis=0) / total"]),
    ('D2', False, ["cv = CountVectorizer()\nX = cv.fit_transform(docs)", "rel = X / X.sum()"]),
    ('D3', True, ["d.filter_extremes(no_below=5, no_above=0.1)"]),
    ('D3', True, ["v = TfidfVectorizer(max_df=0.2)"]),
    ('D3', False, ["d.filter_extremes(no_below=5, no_above=0.5)\nv = CountVectorizer(max_df=2)"]),
    ('D4', True, ["lex = load_knu('SentiWord_info.json')", "df['s'] = [np.mean([lex.get(w, 0) for w in toks]) for toks in df.tokens]"]),
    ('D4', True, ["from nltk.corpus import opinion_lexicon\nscores = {}", "for t in toks:\n    s += scores.get(t, 0)"]),
    ('D4', True, ["import afinn", "for w in words:\n    if w in lexicon:\n        vals.append(lexicon[w])\n    else:\n        vals.append(0)\n    score = np.mean(vals)"]),
    ('D4', False, ["from nltk.corpus import opinion_lexicon", "for w in words:\n    if w in pos:\n        y.append(1)\n    else:\n        y.append(0)"]),
    ('D5', False, ["import pandas as pd", "f = any(c in text for c in ['😀', '!', '?'])"]),
    ('D7d', True, ["ws = [t.split('+') for _, t in lda.print_topics()]"]),
    ('D4', False, ["counts = {}", "for t in toks:\n    s += counts.get(t, 0)"]),
    ('D5', True, ["from sklearn.feature_extraction.text import CountVectorizer", "n = sum(1 for text in df.text if 'war' in text.lower())"]),
    ('D5', True, ["text = open('a.txt').read()", "for kw in keywords:\n    c[kw] = text.count(kw)"]),
    ('D5', True, ["import pandas as pd", "for kw in kws:\n    n = df['review'].str.contains(kw).sum()"]),
    ('D5', False, ["for kw in kws:\n    n = df['review'].str.contains(r'\\b' + kw + r'\\b').sum()", "toks = text.split()\nn = sum(1 for w in toks if w in pos_words)"]),
    ('D6', True, ["null = [stat(np.random.permutation(y)) for _ in range(1000)]", "p = np.mean(np.array(null) >= obs)"]),
    ('D6', True, ["perm_scores = []", "p = np.sum(perm_scores >= obs) / len(perm_scores)"]),
    ('D6', False, ["perm_scores = []", "p = (np.sum(perm_scores >= obs) + 1) / (len(perm_scores) + 1)"]),
    ('D7', True, ["for idx, topic in lda.print_topics(-1):\n    ws = [float(x.split('*')[0]) for x in topic.split('+')]"]),
    ('D7', False, ["topics = lda.show_topics(num_topics=5)", "for t in topics:\n    words = re.findall(r'\"(.*?)\"', t[1])"]),
    ('D7d', True, ["topics = lda.show_topics(num_topics=5)", "for t in topics:\n    words = re.findall(r'\"(.*?)\"', t[1])"]),
    ('D7', True, ["tp = lda.print_topics()", "for i, s in tp:\n    parts = s.split(' + ')\n    w = [p.split('*') for p in parts]\n    df = pd.DataFrame(w, columns=['wt','word'])\n    df['wt'] = df['wt'].astype(float)"]),
    ('D7', True, ["for i, s in lda.print_topics():\n    nums = re.findall(r'[0-9.]+', s)\n    vals = list(map(float, nums))"]),
    ('D7', False, ["topics = lda.show_topics(formatted=False)", "for t in topics:\n    print(t)"]),
    ('D8', True, ["plt.plot(x)\nplt.show()\nplt.savefig('a.png')"]),
    ('D8', False, ["plt.plot(x)\nplt.savefig('a.png')\nplt.show()", "plt.show()\nplt.figure()\nplt.plot(y)\nplt.savefig('b.png')"]),
    ('D9', True, ["model = SentenceTransformer('all-MiniLM-L6-v2')\ndocs = ['한국어 문서입니다 정말로 좋아요', '두번째 문서']"]),
    ('D9', False, ["model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')\ndocs = ['한국어 문서입니다 정말로 좋아요']"]),
    ('D10', True, ["try:\n    x = f()\nexcept:\n    pass"]),
    ('D10', True, ["for a in b:\n    try:\n        x = f(a)\n    except Exception as e:\n        continue"]),
    ('D10', False, ["try:\n    x = f()\nexcept ValueError:\n    pass\nexcept Exception as e:\n    print(e)"]),
]

fails = 0
for det, expect, cells in CASES:
    code_cells = [(i, D.strip_magics(c)) for i, c in enumerate(cells)]
    u = D.Units(code_cells)
    code_text = '\n'.join(c for _, c in code_cells)
    hd = len(D.HANGUL.findall(code_text)) >= 10
    hits = D.detect(u, None, code_text, hd)
    got = any(x[0] == det for x in hits)
    status = 'ok ' if got == expect else 'FAIL'
    if got != expect:
        fails += 1
    print(status, det, 'expect', expect, 'hits', [(x[0], x[1], x[2], x[3]) for x in hits])
print('FAILS:', fails)
