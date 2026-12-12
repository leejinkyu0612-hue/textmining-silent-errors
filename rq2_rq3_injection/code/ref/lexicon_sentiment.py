"""Reference pipeline: lexicon-based document sentiment. Mutation sites: F4a, F4b."""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import checks
import common

ap = argparse.ArgumentParser()
ap.add_argument("--corpus", required=True)
ap.add_argument("--n", type=int, required=True)
ap.add_argument("--lexicon", required=True, choices=["knu", "vader", "huliu"])
ap.add_argument("--out", required=True)
args = ap.parse_args()

docs = common.load_sample(args.corpus, args.n)
gold = common.binary_labels(args.corpus, docs)
lang = common.CORPUS_LANG[args.corpus]
lexicon = common.load_lexicon(args.lexicon)

# content parts of speech that are looked up in the lexicon
CONTENT_TAGS = {"ko": ("NNG", "NNP", "VV", "VA", "XR", "MAG"), "en": ("NN", "JJ", "VB", "RB")}

scores, n_matched, n_tokens = [], [], []
for d in docs:
    toks = [(f, g) for f, g in d["morphs"] if g.startswith(CONTENT_TAGS[lang])]
    matched = []
    for form, tag in toks:
        for key in common.lexicon_keys(form, tag, lang):
            if key in lexicon:
                matched.append(lexicon[key])
                break
    scores.append(float(np.mean(matched)) if matched else np.nan)
    n_matched.append(len(matched))
    n_tokens.append(len(toks))

scores = np.array(scores)
ok = ~np.isnan(scores)
pred = (scores[ok] > 0).astype(int)
pos, neg = scores[ok & (gold == 1)], scores[ok & (gold == 0)]
pooled = np.sqrt(((len(pos) - 1) * pos.var(ddof=1) + (len(neg) - 1) * neg.var(ddof=1))
                 / (len(pos) + len(neg) - 2))
reported = {
    "n_scored": int(ok.sum()),
    "mean_sentiment": float(scores[ok].mean()),
    "accuracy": float((pred == gold[ok]).mean()),
    "cohens_d": float((pos.mean() - neg.mean()) / pooled),
}
chk = {"I4": checks.i4_coverage(n_matched)}
diag = {"scores": scores.tolist(), "n_matched": n_matched, "n_tokens": n_tokens,
        "gold": gold.tolist()}
common.save_output(args.out, vars(args), reported, chk, diag)
