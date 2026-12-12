"""Reference pipeline: top-20 term share table. Mutation site: F2."""
import argparse
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import checks
import common

ap = argparse.ArgumentParser()
ap.add_argument("--corpus", required=True)
ap.add_argument("--n", type=int, required=True)
ap.add_argument("--m", type=int, required=True, help="display vocabulary size (max_features)")
ap.add_argument("--out", required=True)
args = ap.parse_args()

docs = common.load_sample(args.corpus, args.n)
texts = [d["toks_topic"] for d in docs]

vectorizer = CountVectorizer(analyzer=lambda doc: doc, max_features=args.m)
X = vectorizer.fit_transform(texts)
counts = np.asarray(X.sum(axis=0)).ravel()
vocab = vectorizer.get_feature_names_out()

# share of all tokens in the corpus
denominator = sum(sum(1 for w in t if w in vectorizer.vocabulary_) for t in texts)
shares = counts / denominator

order = np.argsort(-counts, kind="stable")[:20]
table = [{"term": str(vocab[i]), "count": int(counts[i]), "share": float(shares[i])}
         for i in order]

reported = {"table": table, "denominator": float(denominator)}
chk = {"I2": checks.i2_denominator(float(denominator), texts)}
diag = {"full_tokens": sum(len(t) for t in texts), "invocab_tokens": int(counts.sum())}
common.save_output(args.out, vars(args), reported, chk, diag)
