"""Reference pipeline: permutation tests of group differences in term use. Mutation site: F6.

Groups: gold positive vs negative (NSMC, IMDB); comp.* vs other newsgroups (20NG).
Statistic: difference in mean per-document relative frequency, two-sided.
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import checks
import common

ap = argparse.ArgumentParser()
ap.add_argument("--corpus", required=True)
ap.add_argument("--n", type=int, required=True)
ap.add_argument("--n_perm", type=int, required=True)
ap.add_argument("--seed", type=int, required=True)
ap.add_argument("--out", required=True)
args = ap.parse_args()

docs = common.load_sample(args.corpus, args.n)
texts = [d["toks_topic"] for d in docs]
group = common.binary_labels(args.corpus, docs).astype(bool)

df = Counter(t for doc in texts for t in set(doc))
terms = [w for w, _ in df.most_common(20)]
Y = np.zeros((len(texts), len(terms)))
for i, doc in enumerate(texts):
    c = Counter(doc)
    for j, w in enumerate(terms):
        Y[i, j] = c[w] / max(len(doc), 1)


def diff(g):
    return Y[g].mean(axis=0) - Y[~g].mean(axis=0)


observed = diff(group)
rng = np.random.default_rng(args.seed)
exceed = np.zeros(len(terms))
for _ in range(args.n_perm):
    exceed += np.abs(diff(rng.permutation(group))) >= np.abs(observed)
pvalues = (exceed + 1) / (args.n_perm + 1)

reported = {"terms": terms, "pvalues": pvalues.tolist(), "observed": observed.tolist()}
chk = {"I6": checks.i6_pfloor(pvalues, args.n_perm)}
diag = {"exceed": exceed.tolist()}
common.save_output(args.out, vars(args), reported, chk, diag)
