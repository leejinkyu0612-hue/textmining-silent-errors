"""Review R1 item 7: one rounding rule (round half up, applied to the shortest decimal repr of
the stored float) for every number quoted in captions / results text.
-> results/r1/rounding_check.csv"""
from __future__ import annotations

import csv
import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

RES = Path(__file__).resolve().parents[1] / "results"
S = json.loads((RES / "summary.json").read_text(encoding="utf-8"))
E = S["rq2_effects"]
MINE = json.loads((RES.parents[1] / "mine" / "results" / "summary.json").read_text(encoding="utf-8"))
R1 = json.loads((RES / "r1" / "r1_core.json").read_text(encoding="utf-8"))


def hu(x: float, dp: int, pct: bool = False) -> str:
    d = Decimal(repr(float(x)))
    if pct:
        d *= 100
    q = Decimal(1).scaleb(-dp)
    return str(d.quantize(q, rounding=ROUND_HALF_UP))


def pick(variant, **cfg):
    return next(e for e in E[variant] if all(e["cfg"].get(k) == v for k, v in cfg.items()))


ROWS = []


def add(label, raw, dp, previously="", pct=False, where=""):
    new = hu(raw, dp, pct) + ("%" if pct else "")
    ROWS.append({"quantity": label, "raw": repr(float(raw)), "decimals": dp,
                 "half_up": new, "previously_quoted": previously,
                 "changed": bool(previously) and previously != new, "where": where})


def main():
    add("F5 aggregate overcount 20NG", pick("F5", corpus="20ng")["aggregate_ratio"]["median"], 2,
        "1.63", where="RQ2 text / tables")
    add("F5 aggregate overcount IMDB", pick("F5", corpus="imdb")["aggregate_ratio"]["median"], 2,
        "1.49", where="RQ2 text")
    add("F5 aggregate overcount NSMC", pick("F5", corpus="nsmc")["aggregate_ratio"]["median"], 2,
        "1.08", where="RQ2 text")
    eng = [pick("F7", corpus=c, k=k)["rank_positions_changed"]["median"]
           for c in ("20ng", "imdb") for k in (10, 20)]
    add("F7 rank positions changed, English min", min(eng), 0, "38%", True, "RQ2 text")
    add("F7 rank positions changed, English max", max(eng), 0, "58%", True, "RQ2 text")
    ko = [pick("F7", corpus="nsmc", k=k)["rank_positions_changed"]["median"] for k in (10, 20)]
    add("F7 rank positions changed, NSMC min", min(ko), 0, "5%", True, "RQ2 text")
    add("F7 rank positions changed, NSMC max", max(ko), 0, "8%", True, "RQ2 text")
    for c, prev in (("20ng", "36.2%"), ("imdb", "60.6%"), ("nsmc", "1.1%")):
        add(f"F3 top-10 words removed, no_above 0.05, k=10, {c}",
            pick("F3_005", corpus=c, k=10)["ref_top10_removed"]["median"], 1, prev, True,
            "Fig.3 caption (new Fig.4)")
    for c in ("20ng", "imdb", "nsmc"):
        e = pick("F2", corpus=c, m=100)
        prev = {"20ng": ("7.06", "6.74", "7.43"), "imdb": ("4.41", "4.36", "4.46"),
                "nsmc": ("2.30", "2.26", "2.35")}[c]
        add(f"F2 inflation m=100 {c}", e["inflation_median"]["median"], 2, prev[0],
            where="Fig.2 caption (new Fig.3)")
        lo, hi = e["detail"]["inflation_ci"]
        add(f"F2 inflation m=100 {c} CI low", lo, 2, prev[1], where="Fig.2 caption")
        add(f"F2 inflation m=100 {c} CI high", hi, 2, prev[2], where="Fig.2 caption")
    m5 = [pick("F2", corpus=c, m=5000)["inflation_median"]["median"] for c in ("20ng", "imdb")]
    add("F2 inflation m=5000 English min", min(m5), 2, "1.23", where="RQ2 text")
    add("F2 inflation m=5000 English max", max(m5), 2, "1.34", where="RQ2 text")
    f1 = [e["share_mad"]["median"] for e in E["F1g"]]
    add("F1 LDA share error min", min(f1), 3, "0.037", where="RQ2 text")
    add("F1 LDA share error max", max(f1), 3, "0.140", where="RQ2 text")
    f1b = [e["share_mad"]["median"] for e in E["F1b"]]
    add("F1 BERTopic share error min", min(f1b), 3, "0.005", where="RQ2 text")
    add("F1 BERTopic share error max", max(f1b), 3, "0.006", where="RQ2 text")
    f6 = [e["share_p0"]["median"] for e in E["F6"]]
    add("F6 share of p = 0, min", min(f6), 0, "35%", True, "RQ2 text")
    add("F6 share of p = 0, max", max(f6), 0, "60%", True, "RQ2 text")
    base = {(b["cfg"]["corpus"], b["cfg"]["k"]): b["jaccard_ref_vs_ref_other_seed"]["median"]
            for b in E["F3_seed_baseline"]}
    for k, prev, prevb in ((10, "0.15", "0.16"), (20, "0.11", "0.13")):
        add(f"F3 NSMC matched Jaccard k={k}", pick("F3_005", corpus="nsmc", k=k)
            ["jaccard_matched"]["median"], 2, prev, where="Fig.3 caption (new Fig.4)")
        add(f"F3 NSMC noise floor median k={k}", base[("nsmc", k)], 2, prevb,
            where="Fig.3 caption (new Fig.4)")
    f9 = pick("F9", corpus="nsmc")["detail"]
    add("F9 NSMC NPMI faulty, max", max(d["mut"]["npmi"] for d in f9), 2, "-0.33", where="RQ2")
    add("F9 NSMC NPMI faulty, min", min(d["mut"]["npmi"] for d in f9), 2, "-0.34", where="RQ2")
    add("F9 NSMC NPMI reference, max", max(d["ref"]["npmi"] for d in f9), 2, "-0.27", where="RQ2")
    add("F9 NSMC NPMI reference, min", min(d["ref"]["npmi"] for d in f9), 2, "-0.29", where="RQ2")
    for r in R1["f4"]:
        tag = f"F4 {r['corpus']}/{r['lexicon']} {r['variant']}"
        add(f"{tag} conditional accuracy diff", r["diff_acc_conditional"], 3,
            where="RQ2 text (revision)")
        add(f"{tag} common-support accuracy diff", r["diff_acc_cs"], 3, where="revision")
        add(f"{tag} correct-and-covered diff", r["diff_correct_and_covered"], 3, where="revision")
        add(f"{tag} Cohen d diff (common support)", r["diff_d_cs"], 2, where="revision")
    for v in ("F4a", "F4b", "F4ab"):
        for e in E[v]:
            for d in e["detail"]:
                add(f"F4 {d['cfg']['corpus']}/{d['cfg']['lexicon']} {v} Cohen d diff (all scored,"
                    " as in v1)", d["diff"]["cohens_d"], 2, where="v1 RQ2 text")
    add("Wilson 95% upper bound, 0/87 false alarms", R1["wilson_upper_0_of_87"], 3, "0.04",
        where="RQ3 text / Fig.5 caption")
    add("Wilson 95% upper bound, 0/87 (percent)", R1["wilson_upper_0_of_87"], 1, pct=True,
        where="RQ3 text")
    pdet = MINE["per_detector"]
    n = MINE["N_unique"]
    for dk, prev in (("D5", "5.7%"), ("D10", "4.2%"), ("D3", "2.8%")):
        add(f"RQ1 {dk} share flagged ({pdet[dk]['notebooks_flagged']}/{n})", pdet[dk]["share"], 1,
            prev, True, "Fig.5 caption (new Fig.2)")
    add("RQ1 D5 precision-adjusted share", pdet["D5"]["precision_adjusted_share"], 1, "2.8%", True,
        "Fig.5 caption (new Fig.2)")
    with open(RES / "r1" / "rounding_check.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(ROWS[0]))
        w.writeheader()
        w.writerows(ROWS)
    for r in ROWS:
        if r["previously_quoted"]:
            print(("CHANGED " if r["changed"] else "ok      ") + f"{r['quantity']}: raw {r['raw']} "
                  f"-> {r['half_up']} (was {r['previously_quoted']})")
    print(len(ROWS), "rows")


if __name__ == "__main__":
    main()
