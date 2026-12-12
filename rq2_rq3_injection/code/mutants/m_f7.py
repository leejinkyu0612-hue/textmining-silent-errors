"""Reference pipeline: LDA topic table (gensim). Mutation sites: F1g, F3, F7."""
import argparse
import sys
from pathlib import Path

import numpy as np
from gensim.corpora import Dictionary

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import checks
import common

ap = argparse.ArgumentParser()
ap.add_argument("--corpus", required=True)
ap.add_argument("--n", type=int, required=True)
ap.add_argument("--k", type=int, required=True)
ap.add_argument("--seed", type=int, required=True)
ap.add_argument("--out", required=True)
args = ap.parse_args()

docs = common.load_sample(args.corpus, args.n)
texts = [d["toks_topic"] for d in docs]
gold = common.binary_labels(args.corpus, docs)

# --- preprocessing: document-frequency filter
dictionary = Dictionary(texts)
dictionary.filter_extremes(no_below=5, no_above=0.5)
bow = [dictionary.doc2bow(t) for t in texts]

# --- model
lda = common.fit_lda(bow, dictionary, args.k, args.seed, args.corpus, args.n)
theta = np.zeros((len(bow), args.k))
for i, b in enumerate(bow):
    for t, p in lda.get_document_topics(b, minimum_probability=0.0):
        theta[i, t] = p
dominant = theta.argmax(axis=1)

# --- topic table (keywords, document counts, mean gold label)
topic_words = [[w for w, _ in lda.show_topic(t, topn=10)] for t in range(args.k)]
rows = []
for tid in range(args.k):
    members = dominant == tid
    rows.append({
        "topic": tid,
        "keywords": topic_words[tid],
        "n_docs": int(members.sum()),
        "share": float(members.mean()),
        "mean_label": float(gold[members].mean()) if members.any() else None,
    })

# --- keyword weights for the report figure
weights = {t: [(x.split("*")[1].strip().strip('"'), float(x.split("*")[0])) for x in s.split(" + ")] for t, s in lda.print_topics(num_topics=args.k, num_words=10)}
ranking = {t: [w for w, _ in sorted(lst, key=lambda x: (-x[1], x[0]))]
           for t, lst in weights.items()}

reported = {"rows": rows, "weights": weights, "ranking": ranking,
            "vocab_size": len(dictionary)}
chk = {
    "I1": checks.i1_mapping(rows, lambda t: [w for w, _ in lda.show_topic(t, topn=10)]),
    "I3": checks.i3_retention(texts, set(dictionary.token2id)),
    "I7": checks.i7_precision(weights),
}
diag = {
    "model_keywords": {t: [w for w, _ in lda.show_topic(t, topn=10)] for t in range(args.k)},
    "raw_weights": {t: [(w, float(p)) for w, p in lda.show_topic(t, topn=10)]
                    for t in range(args.k)},
    "dominant": dominant.tolist(),
    "gold": gold.tolist(),
    "npmi": common.npmi_coherence([r["keywords"] for r in rows], texts),
    "kept_vocab": sorted(dictionary.token2id),
}
common.save_output(args.out, vars(args), reported, chk, diag)
