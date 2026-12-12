"""Review R2 (post-hoc) item 3: small synthetic legitimate / boundary cases for the output checks
I2-I9, calling code/checks.py directly with the primary (and, for I3/I4, sensitivity) thresholds.
A legitimate case that fires = false alarm; a faulty case that does not fire = miss.
-> results/r2/counterexamples.json"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import checks  # noqa: E402

OUT = CODE.parent / "results" / "r2"
OUT.mkdir(exist_ok=True)
CASES = []


def case(cid, check, kind, desc, res, expected_correct_flag):
    fired = bool(res["flag"])
    if kind == "legitimate":
        outcome = "false alarm" if fired else "correct (no flag)"
    else:
        outcome = "correct (flag)" if fired else "miss"
    CASES.append({"case": cid, "check": check, "kind": kind, "description": desc,
                  "value": res.get("value"), "flag": fired,
                  **{k: bool(v) for k, v in res.items() if k in ("flag_lo", "flag_hi")},
                  "outcome": outcome, "correct_answer_flag": expected_correct_flag})


def main():
    rng = np.random.default_rng(0)
    # C1 / I2: share table deliberately computed within the top-20 terms (denominator documented)
    toks = [[f"w{int(x)}" for x in rng.zipf(1.3, 40) if x < 500] for _ in range(200)]
    cnt = Counter(t for d in toks for t in d)
    top20_total = sum(c for _, c in cnt.most_common(20))
    case("C1", "I2", "legitimate", "shares intentionally reported 'within the top-20 terms'; "
         "denominator = top-20 total, stated in the table note",
         checks.i2_denominator(float(top20_total), toks), False)
    # C2 / I3: deliberate removal of very frequent domain words (custom stop list of 25 words)
    freq = Counter(t for d in toks for t in d)
    top100 = [w for w, _ in freq.most_common(100)]
    kept = set(freq) - set(top100[:25])
    case("C2", "I3", "legitimate", "25 of the 100 most frequent words removed on purpose as "
         "domain stop words (e.g. 'movie', 'film' in reviews)", checks.i3_retention(toks, kept),
         False)
    # C3 / I4: domain lexicon with legitimately low coverage (25% of documents matched)
    n_matched = [1] * 250 + [0] * 750
    case("C3", "I4", "legitimate", "small domain lexicon (e.g. clinical terms): 25% of documents "
         "contain a term, which is correct for the domain", checks.i4_coverage(n_matched), False)
    # C4 / I5: substring fault present but overcount < 5% in aggregate
    token_docs = [["art"] * 10 + ["party"] for _ in range(10)]  # 'art' 100 tokens
    reported = {"art": 100 + 3}  # 3 extra substring hits (e.g. in 'party') -> 1.03x
    case("C4", "I5", "faulty", "substring counting adds 3 hits to 100 true tokens "
         "(1.03x, below the 1.05 tolerance)", checks.i5_boundary(reported, token_docs), True)
    # C5 / I6: p-values without +1, but no exceedance count is 0
    n_perm = 100
    exceed = np.array([1, 3, 12, 40, 99])
    case("C5", "I6", "faulty", "p = exceed / n_perm (missing +1) with every exceed >= 1, so no "
         "p-value is 0", checks.i6_pfloor(exceed / n_perm, n_perm), True)
    # C6 / I7: legitimate weights that are exact multiples of 0.001 / tied
    w_exact = {0: [("a", 0.25), ("b", 0.125), ("c", 0.1), ("d", 0.05)]}
    case("C6a", "I7", "legitimate", "full-precision weights that happen to be multiples of 0.001 "
         "(tiny vocabulary / exact fractions)", checks.i7_precision(w_exact), False)
    w_tie = {0: [("a", 0.0731846), ("b", 0.0412339), ("c", 0.0412339)]}
    case("C6b", "I7", "legitimate", "two words with genuinely equal probability (identical "
         "counts in a small topic), full precision", checks.i7_precision(w_tie), False)
    # C7 / I8: simple but legitimate figures
    import matplotlib  # noqa: PLC0415

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # noqa: PLC0415

    for cid, desc, draw in (
            ("C7a", "minimal sparkline: one thin light-grey line, no axes",
             lambda ax: (ax.plot([0, 1, 2, 3], [1, 2, 1.5, 2.2], color="#DDDDDD", lw=0.5),
                         ax.axis("off"))),
            ("C7b", "simple bar chart with axes (3 bars)",
             lambda ax: ax.bar(["a", "b", "c"], [3, 1, 2], color="#4472c4"))):
        fig, ax = plt.subplots(figsize=(6, 4))
        draw(ax)
        png = OUT / f"counterexample_{cid}.png"
        fig.savefig(png, dpi=100)
        plt.close(fig)
        case(cid, "I8", "legitimate", desc, checks.i8_nonblank(str(png)), False)
    # C8 / I9: multilingual model that is not on the allow-list
    texts = ["이 영화 정말 재미있다"] * 8 + ["great movie"] * 2
    case("C8", "I9", "legitimate", "Korean texts embedded with a multilingual model not on the "
         "allow-list (sentence-transformers/LaBSE)",
         checks.i9_script(texts, "LaBSE", {"paraphrase-multilingual-MiniLM-L12-v2"}), False)
    (OUT / "counterexamples.json").write_text(json.dumps(CASES, indent=1, ensure_ascii=False,
                                                         default=float), encoding="utf-8")
    for c in CASES:
        print(c["case"], c["check"], c["kind"], round(float(c["value"]), 4)
              if c["value"] is not None else None, c["flag"],
              {k: c[k] for k in ("flag_lo", "flag_hi") if k in c}, c["outcome"])


if __name__ == "__main__":
    main()
