"""Reference pipeline: BERTopic topic table. Mutation sites: F1b, F9."""
import argparse
import sys
from pathlib import Path

import numpy as np
from bertopic import BERTopic
from hdbscan import HDBSCAN
from sklearn.feature_extraction.text import CountVectorizer
from umap import UMAP

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import checks
import common

ap = argparse.ArgumentParser()
ap.add_argument("--corpus", required=True)
ap.add_argument("--n", type=int, required=True)
ap.add_argument("--seed", type=int, required=True)
ap.add_argument("--out", required=True)
args = ap.parse_args()

docs = common.load_sample(args.corpus, args.n)
raw = [d["text"] for d in docs]
texts = [d["toks_topic"] for d in docs]
gold = common.binary_labels(args.corpus, docs)
lang = common.CORPUS_LANG[args.corpus]

# --- embeddings (English corpus: English model; Korean corpus: multilingual model)
EMBED_MODEL = {"en": "all-MiniLM-L6-v2", "ko": "paraphrase-multilingual-MiniLM-L12-v2"}[lang]
emb = common.embed(raw, EMBED_MODEL, args.corpus, args.n)

umap_model = UMAP(n_neighbors=15, n_components=5, min_dist=0.0, metric="cosine",
                  random_state=args.seed)
hdbscan_model = HDBSCAN(min_cluster_size=10, metric="euclidean",
                        cluster_selection_method="eom", prediction_data=True)
vectorizer = CountVectorizer(tokenizer=str.split, lowercase=False, token_pattern=None)
# language='english' (the default) strips non-ASCII characters before c-TF-IDF
topic_model = BERTopic(language={"en": "english", "ko": "multilingual"}[lang],
                       umap_model=umap_model, hdbscan_model=hdbscan_model,
                       vectorizer_model=vectorizer, top_n_words=10)
assigned, _ = topic_model.fit_transform([" ".join(t) for t in texts], embeddings=emb)
assigned = np.asarray(assigned)

# --- topic table
info = topic_model.get_topic_info()
rows = []
for tid, count in zip(info["Topic"], info["Count"]):
    words = topic_model.get_topic(tid + 1)
    members = assigned == tid
    rows.append({
        "topic": int(tid),
        "keywords": [w for w, _ in words] if words else [],
        "n_docs": int(count),
        "share": float(count) / len(docs),
        "mean_label": float(gold[members].mean()) if members.any() else None,
    })

reported = {"rows": rows, "embedding_model": EMBED_MODEL,
            "n_topics": int((info["Topic"] >= 0).sum()),
            "outlier_share": float((assigned == -1).mean())}
chk = {
    "I1": checks.i1_mapping(rows, lambda t: [w for w, _ in (topic_model.get_topic(t) or [])]),
    "I9": checks.i9_script(raw, EMBED_MODEL, common.MULTILINGUAL_MODELS),
}
model_kw = {int(t): [w for w, _ in (topic_model.get_topic(t) or [])] for t in info["Topic"]}
diag = {
    "model_keywords": model_kw,
    "assigned": assigned.tolist(),
    "gold": gold.tolist(),
    "npmi": common.npmi_coherence([v for t, v in model_kw.items() if t >= 0], texts),
    "sizes": [int(c) for t, c in zip(info["Topic"], info["Count"]) if t >= 0],
}
common.save_output(args.out, vars(args), reported, chk, diag)
