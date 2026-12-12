"""Lightweight invariant checks I1-I9 (pre-specified thresholds; see README).

Each check returns {"flag": bool (primary threshold), "value": float|None, and
"flag_lo"/"flag_hi" for the pre-specified sensitivity thresholds where applicable}.
Checks only use objects that exist in an ordinary analysis notebook (the fitted model,
token lists, the reported table) plus an independent recount where stated.
"""
from __future__ import annotations

import re
from collections import Counter

import numpy as np

I3_THRESHOLDS = (0.20, 0.10, 0.30)  # primary, sensitivity lo, sensitivity hi
I4_THRESHOLDS = (0.30, 0.20, 0.40)
I5_THRESHOLD = 1.05
I8_MIN_STD = 1.0  # grayscale std (0-255) below which the PNG is treated as blank
HANGUL = re.compile(r"[\uac00-\ud7a3\u1100-\u11ff\u3130-\u318f]")


def i1_mapping(rows: list[dict], model_keywords) -> dict:
    """I1: displayed keywords for topic id t must equal the model's keywords for t."""
    mism = 0
    for r in rows:
        mk = model_keywords(r["topic"])
        if list(r["keywords"]) != list(mk):
            mism += 1
    return {"flag": mism > 0, "value": mism / max(len(rows), 1)}


def i2_denominator(reported_denominator: float, token_lists: list[list[str]]) -> dict:
    """I2: share denominator must equal the full-corpus token count (independent recount)."""
    full = sum(len(t) for t in token_lists)
    ratio = reported_denominator / full if full else float("nan")
    return {"flag": abs(ratio - 1.0) > 1e-9, "value": ratio}


def i3_retention(token_lists: list[list[str]], kept_vocab: set[str]) -> dict:
    """I3: share of the 100 most frequent (non-stopword) terms removed by filtering."""
    freq = Counter(t for doc in token_lists for t in doc)
    top = [w for w, _ in freq.most_common(100)]
    removed = sum(1 for w in top if w not in kept_vocab) / max(len(top), 1)
    p, lo, hi = I3_THRESHOLDS
    return {"flag": removed > p, "flag_lo": removed > lo, "flag_hi": removed > hi,
            "value": removed}


def i4_coverage(n_matched_per_doc) -> dict:
    """I4: document-level lexicon match rate (share of docs with >=1 lexicon hit)."""
    arr = np.asarray(n_matched_per_doc)
    cov = float((arr > 0).mean()) if arr.size else float("nan")
    p, lo, hi = I4_THRESHOLDS
    return {"flag": cov < p, "flag_lo": cov < lo, "flag_hi": cov < hi, "value": cov}


def i5_boundary(reported_counts: dict[str, int], token_lists: list[list[str]]) -> dict:
    """I5: reported term counts vs token-boundary recount (aggregate over reported terms)."""
    freq = Counter(t for doc in token_lists for t in doc)
    rep = sum(reported_counts.values())
    tok = sum(freq[t] for t in reported_counts)
    ratio = rep / tok if tok else float("nan")
    return {"flag": ratio > I5_THRESHOLD, "value": ratio}


def i6_pfloor(pvalues, n_perm: int) -> dict:
    """I6: a permutation p-value can never be below 1/(n_perm+1)."""
    p = np.asarray(pvalues, dtype=float)
    floor = 1.0 / (n_perm + 1)
    bad = float((p < floor - 1e-12).mean())
    return {"flag": bad > 0, "value": bad}


def i7_precision(weights: dict) -> dict:
    """I7: weights look parsed from formatted strings (all multiples of 0.001) or tie."""
    all_w, ties = [], 0
    for lst in weights.values():
        ws = [float(w) for _, w in lst]
        all_w.extend(ws)
        ties += len(ws) - len(set(ws))
    rounded = bool(all_w) and all(abs(w * 1000 - round(w * 1000)) < 1e-9 for w in all_w)
    return {"flag": rounded or ties > 0, "value": ties, "rounded": rounded}


def i8_nonblank(png_path: str) -> dict:
    """I8: the saved figure must not be blank (grayscale pixel std)."""
    import matplotlib.image as mpimg  # noqa: PLC0415

    img = mpimg.imread(png_path)
    if img.ndim == 3:
        img = img[..., :3].mean(axis=2)
    std = float(np.std(img) * (255.0 if img.max() <= 1.0 else 1.0))
    return {"flag": std < I8_MIN_STD, "value": std}


def i9_script(texts: list[str], embedding_model: str, multilingual: set[str]) -> dict:
    """I9: >50% of documents contain Hangul but the embedding model is not multilingual."""
    share = float(np.mean([bool(HANGUL.search(t)) for t in texts])) if texts else 0.0
    return {"flag": share > 0.5 and embedding_model not in multilingual, "value": share}
