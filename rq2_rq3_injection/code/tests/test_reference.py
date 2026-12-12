"""Review R1 (post-hoc) item 3: unit tests of the reference pipelines on tiny synthetic inputs
whose correct outputs can be computed by hand.

Independence from the invariant checks: every function in checks.py (I1-I9) is replaced by a
stub before a script runs, and no test reads a check result. The scripts are executed with
runpy in this process; data loading, model fitting and output saving are monkeypatched.

Run:  python -m pytest tests -q
Optional: K14_SCRIPT_OVERRIDE="lda_topics.py=mutants/m_f1g.py" runs the same tests against a
mutant instead of the reference script (used to show the tests can fail).
"""
from __future__ import annotations

import math
import os
import runpy
import sys
import types
from pathlib import Path

import numpy as np
import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
import checks  # noqa: E402
import common  # noqa: E402


def script(name: str) -> Path:
    ov = os.environ.get("K14_SCRIPT_OVERRIDE", "")
    if ov:
        tgt, path = ov.split("=", 1)
        if tgt == name:
            return CODE / path
    return CODE / "ref" / name


@pytest.fixture
def harness(monkeypatch, tmp_path):
    """Patch data loading / saving and stub out all invariant checks."""
    saved = {}
    for fn in [f for f in dir(checks) if f.startswith("i") and f[1].isdigit()]:
        monkeypatch.setattr(checks, fn, lambda *a, **k: {"flag": False, "value": None})
    monkeypatch.setattr(common, "save_output",
                        lambda out, cfg, rep, chk, diag: saved.update(
                            reported=rep, diagnostics=diag, config=cfg))
    monkeypatch.setattr(common, "npmi_coherence", lambda *a, **k: 0.0)

    def run(name, docs, argv):
        monkeypatch.setattr(common, "load_sample", lambda corpus, n: docs)
        monkeypatch.setattr(sys, "argv", [name, *argv, f"--out={tmp_path / 'out.json'}"])
        runpy.run_path(str(script(name)), run_name="__main__")
        return saved

    run.tmp = tmp_path
    return run


# ---------------------------------------------------------------- 1 LDA topic id <-> keywords
def lda_docs():
    a, b = ["apple", "banana", "cherry"], ["dog", "eel", "fox"]
    docs = [{"toks_topic": list(a), "label": "comp.graphics", "text": " ".join(a)}
            for _ in range(10)]
    docs += [{"toks_topic": list(b), "label": "rec.autos", "text": " ".join(b)}
             for _ in range(10)]
    return docs


class FakeLDA:
    """Topic 0 = fruit words, topic 1 = animal words (hand-specified)."""
    WORDS = {0: [("apple", 0.5), ("banana", 0.3), ("cherry", 0.2)],
             1: [("dog", 0.6), ("eel", 0.25), ("fox", 0.15)]}

    def __init__(self, dictionary):
        self.apple = dictionary.token2id["apple"]

    def show_topic(self, t, topn=10):
        return self.WORDS[t][:topn]

    def get_document_topics(self, bow, minimum_probability=0.0):
        ids = {i for i, _ in bow}
        return [(0, 0.9), (1, 0.1)] if self.apple in ids else [(0, 0.2), (1, 0.8)]


def test_lda_topic_table_maps_ids_to_own_keywords(harness, monkeypatch):
    monkeypatch.setattr(common, "fit_lda", lambda bow, d, k, s, c, n: FakeLDA(d))
    out = harness("lda_topics.py", lda_docs(), ["--corpus=20ng", "--n=20", "--k=2", "--seed=1"])
    rows = {r["topic"]: r for r in out["reported"]["rows"]}
    assert rows[0]["keywords"] == ["apple", "banana", "cherry"]
    assert rows[1]["keywords"] == ["dog", "eel", "fox"]
    assert rows[0]["n_docs"] == 10 and rows[1]["n_docs"] == 10
    assert rows[0]["mean_label"] == 1.0 and rows[1]["mean_label"] == 0.0  # comp.* = 1


def test_lda_weights_equal_model_api(harness, monkeypatch):
    from gensim.models import LdaModel

    box = {}

    def fit(bow, d, k, s, c, n):
        box["m"] = LdaModel(bow, id2word=d, num_topics=k, random_state=s, passes=2)
        return box["m"]

    monkeypatch.setattr(common, "fit_lda", fit)
    out = harness("lda_topics.py", lda_docs(), ["--corpus=20ng", "--n=20", "--k=2", "--seed=1"])
    for t in range(2):
        api = [(w, float(p)) for w, p in box["m"].show_topic(t, topn=10)]
        assert [tuple(x) for x in out["reported"]["weights"][t]] == api
        assert out["reported"]["rows"][t]["keywords"] == [w for w, _ in api]


def test_lda_df_filter_keeps_words_at_half_of_documents(harness, monkeypatch):
    monkeypatch.setattr(common, "fit_lda", lambda bow, d, k, s, c, n: FakeLDA(d))
    out = harness("lda_topics.py", lda_docs(), ["--corpus=20ng", "--n=20", "--k=2", "--seed=1"])
    # every word occurs in 10 of 20 documents (df share 0.5 <= no_above 0.5): nothing removed
    assert out["reported"]["vocab_size"] == 6


# ---------------------------------------------------------------- 2 term share
def test_term_share_uses_corpus_total(harness):
    docs = [{"toks_topic": ["a", "a", "b"]}, {"toks_topic": ["a", "c"]}]
    out = harness("term_share.py", docs, ["--corpus=20ng", "--n=2", "--m=1"])
    tab = out["reported"]["table"]
    assert tab[0]["term"] == "a" and tab[0]["count"] == 3
    assert math.isclose(tab[0]["share"], 3 / 5)  # 5 tokens in the corpus, not 3 in-vocab
    out = harness("term_share.py", docs, ["--corpus=20ng", "--n=2", "--m=3"])
    shares = {r["term"]: r["share"] for r in out["reported"]["table"]}
    assert shares == pytest.approx({"a": 0.6, "b": 0.2, "c": 0.2})


# ---------------------------------------------------------------- 3 token vs substring
def test_term_count_counts_tokens_not_substrings(harness):
    docs = [{"toks_topic": ["cat", "category", "cat"], "text": "Cat category cat"},
            {"toks_topic": ["category"], "text": "category"}]
    out = harness("term_count.py", docs, ["--corpus=20ng", "--n=2"])
    counts = dict(out["reported"]["table"])
    assert counts == {"cat": 2, "category": 2}  # substring counting would give cat = 4


# ---------------------------------------------------------------- 4 lexicon scoring
def test_lexicon_scoring_unmatched_is_missing(harness, monkeypatch):
    lex = {"good": 2.0, "bad": -2.0, "fine": 1.0}
    monkeypatch.setattr(common, "load_lexicon", lambda name: lex)
    docs = [
        {"label": 1, "morphs": [["good", "JJ"], ["movie", "NN"]]},      # score 2  -> pos
        {"label": 0, "morphs": [["bad", "JJ"], ["fine", "RB"]]},        # (-2+1)/2 -> neg
        {"label": 1, "morphs": [["plot", "NN"], ["the", "DT"]]},        # no match -> missing
        {"label": 0, "morphs": [["good", "JJ"], ["bad", "JJ"]]},        # 0 -> neg (score > 0 rule)
        {"label": 1, "morphs": [["good", "DT"]]},                       # DT not looked up
    ]
    out = harness("lexicon_sentiment.py", docs, ["--corpus=imdb", "--n=5", "--lexicon=vader"])
    s = out["diagnostics"]["scores"]
    assert s[0] == 2.0 and s[1] == -0.5 and s[3] == 0.0
    assert s[2] is None or math.isnan(s[2])
    assert s[4] is None or math.isnan(s[4])
    assert out["diagnostics"]["n_matched"] == [1, 2, 0, 2, 0]
    assert out["reported"]["n_scored"] == 3
    assert out["reported"]["accuracy"] == pytest.approx(1.0)  # docs 0,1,3 all correct


def test_lexicon_korean_dictionary_forms(harness, monkeypatch):
    lex = {"좋다": 2.0, "최악": -2.0}
    monkeypatch.setattr(common, "load_lexicon", lambda name: lex)
    docs = [{"label": 1, "morphs": [["좋", "VA"], ["영화", "NNG"]]},
            {"label": 0, "morphs": [["최악", "NNG"]]}]
    out = harness("lexicon_sentiment.py", docs, ["--corpus=nsmc", "--n=2", "--lexicon=knu"])
    assert out["diagnostics"]["scores"] == [2.0, -2.0]


# ---------------------------------------------------------------- 5 permutation p with +1
def test_perm_p_two_docs_is_one(harness):
    docs = [{"toks_topic": ["a"], "label": 1}, {"toks_topic": ["b"], "label": 0}]
    out = harness("perm_test.py", docs, ["--corpus=imdb", "--n=2", "--n_perm=99", "--seed=1"])
    # any relabelling of two documents gives |diff| equal to the observed one -> p = 100/100
    assert out["reported"]["pvalues"] == [1.0, 1.0]


def test_perm_p_floor_and_value(harness):
    docs = [{"toks_topic": ["a"], "label": 1}, {"toks_topic": ["a"], "label": 1},
            {"toks_topic": ["b"], "label": 0}, {"toks_topic": ["b"], "label": 0}]
    n_perm = 2000
    out = harness("perm_test.py", docs, ["--corpus=imdb", "--n=4", f"--n_perm={n_perm}",
                                         "--seed=1"])
    p = np.array(out["reported"]["pvalues"])
    exceed = np.array(out["diagnostics"]["exceed"])
    assert np.allclose(p, (exceed + 1) / (n_perm + 1))
    assert (p >= 1 / (n_perm + 1)).all() and (p <= 1).all()
    # 2 of the 6 equally likely relabellings reach |diff| = 1 -> p close to 1/3
    assert abs(p[0] - 1 / 3) < 0.05


# ---------------------------------------------------------------- 6 figure not blank
def test_figure_png_not_blank(harness):
    import matplotlib.image as mpimg

    docs = [{"toks_topic": ["x"] * 5 + ["y"] * 3 + ["z"]}]
    out = harness("figure.py", docs, ["--corpus=20ng", "--n=1"])
    img = mpimg.imread(out["reported"]["png"])[..., :3].mean(axis=2)
    assert (img < 0.9).mean() > 0.01  # some non-white pixels (bars, axes, labels)


# ---------------------------------------------------------------- 7 BERTopic: embedding + mapping
def fake_bertopic_modules(record):
    import pandas as pd

    class FakeBERTopic:
        TOPICS = {-1: [("noise", 0.1)], 0: [("alpha", 0.5)], 1: [("beta", 0.4)]}

        def __init__(self, **kw):
            record["language"] = kw.get("language")

        def fit_transform(self, docs, embeddings=None):
            self.assigned = [0, 0, 1, -1]
            return self.assigned, None

        def get_topic_info(self):
            return pd.DataFrame({"Topic": [-1, 0, 1], "Count": [1, 2, 1]})

        def get_topic(self, t):
            return self.TOPICS.get(t, False)

    mods = {"bertopic": types.SimpleNamespace(BERTopic=FakeBERTopic),
            "hdbscan": types.SimpleNamespace(HDBSCAN=lambda **kw: None),
            "umap": types.SimpleNamespace(UMAP=lambda **kw: None)}
    return mods


@pytest.mark.parametrize("corpus,model,lang", [
    ("nsmc", "paraphrase-multilingual-MiniLM-L12-v2", "multilingual"),
    ("20ng", "all-MiniLM-L6-v2", "english")])
def test_bertopic_embedding_model_and_mapping(harness, monkeypatch, corpus, model, lang):
    record = {}
    for name, mod in fake_bertopic_modules(record).items():
        monkeypatch.setitem(sys.modules, name, mod)
    monkeypatch.setattr(common, "embed", lambda texts, m, c, n: record.setdefault("model", m)
                        and np.zeros((len(texts), 2)))
    lab = (lambda i: i % 2) if corpus == "nsmc" else (lambda i: "comp.x" if i % 2 else "rec.y")
    docs = [{"text": f"doc {i}", "toks_topic": ["w"], "label": lab(i)} for i in range(4)]
    out = harness("bertopic_topics.py", docs, [f"--corpus={corpus}", "--n=4", "--seed=1"])
    assert record["model"] == model and record["language"] == lang
    rows = {r["topic"]: r for r in out["reported"]["rows"]}
    assert rows[0]["keywords"] == ["alpha"] and rows[1]["keywords"] == ["beta"]
    assert rows[-1]["keywords"] == ["noise"]
    assert rows[0]["n_docs"] == 2
