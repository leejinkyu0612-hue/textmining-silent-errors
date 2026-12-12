"""Draw the pre-specified samples (seed 2026, stratified by gold label) and tokenize once.

Usage: python prep_data.py --n 1000 [--embed]
Writes data/samples/{corpus}_n{n}.jsonl with fields:
  id, text, label, toks_topic (topic-model tokens), morphs ([form, tag] for every token).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

EN_TOKEN = re.compile(r"[a-z]+(?:'[a-z]+)?")
KO_TOPIC_TAGS = ("NNG", "NNP")


def nltk_setup():
    import nltk

    common.NLTK_DIR.mkdir(parents=True, exist_ok=True)
    nltk.data.path.insert(0, str(common.NLTK_DIR))
    for res in ("vader_lexicon", "opinion_lexicon", "averaged_perceptron_tagger_eng"):
        nltk.download(res, download_dir=str(common.NLTK_DIR), quiet=True)


def load_raw(corpus: str):
    if corpus == "20ng":
        from sklearn.datasets import fetch_20newsgroups

        b = fetch_20newsgroups(subset="all", remove=("headers", "footers", "quotes"),
                               data_home=str(common.DATA / "sklearn_data"))
        texts = [t.strip() for t in b.data]
        labels = [b.target_names[i] for i in b.target]
        ids = [f"20ng_{i}" for i in range(len(texts))]
    elif corpus == "nsmc":
        import pandas as pd

        df = pd.read_csv(common.DATA / "nsmc_ratings_test.txt", sep="\t", quoting=3,
                         dtype={"id": str, "document": str, "label": int})
        df = df.dropna(subset=["document"])
        texts = [t.strip() for t in df["document"]]
        labels = df["label"].tolist()
        ids = df["id"].tolist()
    elif corpus == "imdb":
        texts, labels, ids = [], [], []
        for lab, sub in ((1, "pos"), (0, "neg")):
            d = common.DATA / "aclImdb" / "test" / sub
            for f in sorted(d.glob("*.txt")):
                t = f.read_text(encoding="utf-8").replace("<br />", " ").strip()
                texts.append(t)
                labels.append(lab)
                ids.append(f"imdb_{sub}_{f.stem}")
    else:
        raise ValueError(corpus)
    keep = [i for i, t in enumerate(texts) if t]  # pre-specified: drop empty documents
    return [texts[i] for i in keep], [labels[i] for i in keep], [ids[i] for i in keep]


def draw(labels, n: int) -> np.ndarray:
    from sklearn.model_selection import train_test_split

    idx = np.arange(len(labels))
    sel, _ = train_test_split(idx, train_size=n, stratify=labels,
                              random_state=common.SAMPLE_SEED)
    return np.sort(sel)


def tokenize(corpus: str, texts: list[str]):
    lang = common.CORPUS_LANG[corpus]
    out = []
    if lang == "en":
        import nltk
        from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

        tagger = nltk.tag.PerceptronTagger()  # same tagger nltk.pos_tag uses, loaded once
        for t in texts:
            toks = EN_TOKEN.findall(t.lower())
            tags = [tg for _, tg in tagger.tag(toks)] if toks else []
            topic = [w for w in toks if len(w) >= 3 and "'" not in w
                     and w not in ENGLISH_STOP_WORDS]
            out.append({"toks_topic": topic, "morphs": [[w, g] for w, g in zip(toks, tags)]})
    else:
        from kiwipiepy import Kiwi

        kiwi = Kiwi()
        for res in kiwi.tokenize(texts):
            morphs = [[tk.form, tk.tag] for tk in res]
            topic = [f for f, g in morphs if g.startswith(KO_TOPIC_TAGS) and len(f) >= 2]
            out.append({"toks_topic": topic, "morphs": morphs})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--corpora", nargs="+", default=["20ng", "nsmc", "imdb"])
    ap.add_argument("--embed", action="store_true", help="precompute embeddings for BERTopic")
    args = ap.parse_args()
    nltk_setup()
    common.SAMPLES.mkdir(parents=True, exist_ok=True)
    meta = {}
    for corpus in args.corpora:
        t0 = time.time()
        path = common.SAMPLES / f"{corpus}_n{args.n}.jsonl"
        if not path.exists():
            texts, labels, ids = load_raw(corpus)
            sel = draw(labels, args.n)
            toks = tokenize(corpus, [texts[i] for i in sel])
            with open(path, "w", encoding="utf-8") as fh:
                for j, i in enumerate(sel):
                    rec = {"id": ids[i], "text": texts[i], "label": labels[i], **toks[j]}
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            meta[corpus] = {"population": len(texts), "n": int(len(sel))}
        docs = common.load_sample(corpus, args.n)
        if args.embed and corpus in ("20ng", "nsmc"):
            models = ["all-MiniLM-L6-v2"]
            if corpus == "nsmc":
                models.append("paraphrase-multilingual-MiniLM-L12-v2")
            for m in models:
                common.embed([d["text"] for d in docs], m, corpus, args.n)
        print(f"{corpus}: n={len(docs)} {time.time() - t0:.1f}s", flush=True)
    if meta:
        mpath = common.SAMPLES / f"meta_n{args.n}.json"
        old = json.loads(mpath.read_text(encoding="utf-8")) if mpath.exists() else {}
        old.update(meta)
        mpath.write_text(json.dumps(old, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
