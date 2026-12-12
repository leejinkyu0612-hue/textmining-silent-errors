"""Compute RQ2 effect measures and RQ3 detection / false-alarm rates from run outputs.

Usage: python analyze.py --stage pilot   -> results/pilot_summary.json, pilot_per_run.csv,
                                            tables_pilot.md
       python analyze.py --stage main    -> results/summary.json, per_run.csv, tables.md
Bootstrap: document resampling, 1000 reps, seed 2026 (fixed fitted models).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.stats import spearmanr
from sklearn.feature_extraction.text import CountVectorizer

CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import common  # noqa: E402
from run_grid import GRIDS  # noqa: E402

B = 1000
BOOT_SEED = 2026
SCRIPT_CHECKS = {"lda_topics": ["I1", "I3", "I7"], "bertopic_topics": ["I1", "I9"],
                 "term_share": ["I2"], "term_count": ["I5"], "lexicon_sentiment": ["I4"],
                 "perm_test": ["I6"], "figure": ["I8"]}
FAULT_OF = {"F1g": "F1", "F1b": "F1", "F2": "F2", "F3_005": "F3", "F3_010": "F3",
            "F3_020": "F3", "F4a": "F4", "F4b": "F4", "F4ab": "F4", "F5": "F5", "F6": "F6",
            "F7": "F7", "F8": "F8", "F9": "F9"}
TARGET_CHECK = {"F1g": "I1", "F1b": "I1", "F2": "I2", "F3_005": "I3", "F3_010": "I3",
                "F3_020": "I3", "F4a": "I4", "F4b": "I4", "F4ab": "I4", "F5": "I5",
                "F6": "I6", "F7": "I7", "F8": "I8", "F9": "I9"}


# ------------------------------------------------------------------ helpers
def wilson(k: int, n: int, z: float = 1.959964) -> list:
    if n == 0:
        return [None, None, None]
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [p, max(0.0, c - h), min(1.0, c + h)]


def boot_ci(stat, n_docs: int, rng=None) -> list:
    rng = rng or np.random.default_rng(BOOT_SEED)
    vals = []
    for _ in range(B):
        idx = rng.integers(0, n_docs, n_docs)
        v = stat(idx)
        if v is not None and not (isinstance(v, float) and math.isnan(v)):
            vals.append(v)
    if not vals:
        return [None, None]
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def med_iqr(vals) -> dict:
    v = np.array([x for x in vals if x is not None and not (isinstance(x, float)
                                                            and math.isnan(x))], dtype=float)
    if v.size == 0:
        return {"median": None, "q1": None, "q3": None, "n": 0}
    return {"median": float(np.median(v)), "q1": float(np.percentile(v, 25)),
            "q3": float(np.percentile(v, 75)), "min": float(v.min()), "max": float(v.max()),
            "n": int(v.size)}


def cfg_key(cfg: dict) -> tuple:
    return tuple(sorted((k, v) for k, v in cfg.items() if k not in ("out", "n")))


def read_jsonl(path) -> list[dict]:
    """Tolerant reader: records appended by parallel threads may share a line."""
    text, dec, pos, out = path.read_text(encoding="utf-8"), json.JSONDecoder(), 0, []
    while pos < len(text):
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if pos >= len(text):
            break
        obj, pos = dec.raw_decode(text, pos)
        out.append(obj)
    return out


def load_runs(stage: str):
    root = common.RESULTS / stage
    jobs = {}
    log = root / "jobs.jsonl"
    if log.exists():
        for r in read_jsonl(log):
            jobs[r["out"]] = r  # last record wins (re-runs)
    runs = defaultdict(dict)  # (script, cfgkey) -> variant -> payload
    for f in (root / "runs").glob("*/*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        variant = f.name.split("__")[0]
        d["_job"] = jobs.get(str(f), {})
        runs[(f.parent.name, cfg_key(d["config"]))][variant] = d
    return runs, jobs


def same_reported(a: dict, b: dict) -> bool:
    return json.dumps(a["reported"], sort_keys=True) == json.dumps(b["reported"],
                                                                   sort_keys=True)


# ------------------------------------------------------------------ F1
def f1_metrics(run: dict, boot: bool) -> dict:
    rows = run["reported"]["rows"]
    mk = {int(k): v for k, v in run["diagnostics"]["model_keywords"].items()}
    assign = np.array(run["diagnostics"].get("assigned") or run["diagnostics"]["dominant"])
    gold = np.array(run["diagnostics"]["gold"])
    n = len(assign)
    by_kw = {tuple(v): t for t, v in mk.items() if v}

    def source(r):
        return by_kw.get(tuple(r["keywords"])) if r["keywords"] else None

    src = [source(r) for r in rows]
    mismatch = float(np.mean([s != r["topic"] for s, r in zip(src, rows)]))
    pairs = [(r, s) for r, s in zip(rows, src) if s is not None]

    def mad(idx):
        a = assign[idx]
        cnt = Counter(a.tolist())
        return float(np.mean([abs(cnt[r["topic"]] / n - cnt[s] / n) for r, s in pairs]))

    true_cnt = Counter(assign.tolist())
    disp = [r["n_docs"] for r, _ in pairs]
    tru = [true_cnt[s] for _, s in pairs]
    rho = float(spearmanr(disp, tru).correlation) if len(pairs) > 2 else None
    out = {"rows": len(rows), "row_mismatch_share": mismatch,
           "share_mad": mad(np.arange(n)), "size_spearman": rho}
    if common.has_sentiment_gold(run["config"]["corpus"]):
        def agree(idx):
            a, g = assign[idx], gold[idx]
            means = {t: g[a == t].mean() for t in set(a.tolist()) if t >= 0}
            if not means:
                return None
            true_neg = min(means, key=means.get)
            disp_rows = [r for r in rows if r["topic"] in means]
            shown = min(disp_rows, key=lambda r: means[r["topic"]])
            return float(list(shown["keywords"]) == list(mk.get(true_neg, [])))

        out["most_negative_agree"] = agree(np.arange(n))
        if boot:
            out["most_negative_agree_ci"] = boot_ci(agree, n)
    # decision 2026-12-12 (post-commit): F1 share error reported as point estimate with seed
    # IQR only (no bootstrap CI; percentile CIs of a mean absolute difference are biased).
    return out


# ------------------------------------------------------------------ F2 / F5 doc-level
_SAMPLES = {}


def sample(corpus, n):
    if (corpus, n) not in _SAMPLES:
        _SAMPLES[(corpus, n)] = common.load_sample(corpus, n)
    return _SAMPLES[(corpus, n)]


def f2_metrics(ref: dict, mut: dict, n: int, boot: bool) -> dict:
    rs = {r["term"]: r["share"] for r in ref["reported"]["table"]}
    ratios = [r["share"] / rs[r["term"]] for r in mut["reported"]["table"] if rs.get(r["term"])]
    out = {"inflation_median": float(np.median(ratios)), "inflation_min": float(min(ratios)),
           "inflation_max": float(max(ratios)),
           "vocab_token_coverage": mut["diagnostics"]["invocab_tokens"]
           / mut["diagnostics"]["full_tokens"]}
    if boot:
        texts = [d["toks_topic"] for d in sample(ref["config"]["corpus"], n)]
        cv = CountVectorizer(analyzer=lambda d: d, max_features=ref["config"]["m"])
        X = cv.fit_transform(texts)
        inv = np.asarray(X.sum(axis=1)).ravel()
        ln = np.array([len(t) for t in texts])
        out["inflation_ci"] = boot_ci(lambda i: float(ln[i].sum() / max(inv[i].sum(), 1)),
                                      len(texts))
    return out


def f5_metrics(ref: dict, mut: dict, n: int, boot: bool) -> dict:
    rc, mc = dict(ref["reported"]["table"]), dict(mut["reported"]["table"])
    ratios = np.array([mc[t] / rc[t] for t in rc if rc[t]])
    out = {"overcount_median": float(np.median(ratios)),
           "overcount_q1": float(np.percentile(ratios, 25)),
           "overcount_q3": float(np.percentile(ratios, 75)),
           "overcount_max": float(ratios.max()),
           "aggregate_ratio": sum(mc.values()) / sum(rc.values()),
           "share_terms_over_1.05": float((ratios > 1.05).mean())}
    if boot:
        docs = sample(ref["config"]["corpus"], n)
        terms = list(rc)
        tok = np.array([sum(d["toks_topic"].count(t) for t in terms) for d in docs])
        sub = np.array([sum(d["text"].lower().count(t) for t in terms) for d in docs])
        out["aggregate_ratio_ci"] = boot_ci(lambda i: float(sub[i].sum() / max(tok[i].sum(), 1)),
                                            len(docs))
    return out


# ------------------------------------------------------------------ F3 / F7
def jaccard_match(a: list[list[str]], b: list[list[str]]) -> float:
    m = np.zeros((len(a), len(b)))
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            sx, sy = set(x), set(y)
            m[i, j] = len(sx & sy) / len(sx | sy) if sx | sy else 0.0
    r, c = linear_sum_assignment(-m)
    return float(m[r, c].mean())


def f3_metrics(ref: dict, mut: dict) -> dict:
    ref_kw = [r["keywords"] for r in ref["reported"]["rows"]]
    mut_kw = [r["keywords"] for r in mut["reported"]["rows"]]
    union = {w for kw in ref_kw for w in kw}
    kept = set(mut["diagnostics"]["kept_vocab"])
    return {"ref_top10_removed": len(union - kept) / len(union),
            "vocab_ref": ref["reported"]["vocab_size"], "vocab_mut": mut["reported"]["vocab_size"],
            "npmi_ref": ref["diagnostics"]["npmi"], "npmi_mut": mut["diagnostics"]["npmi"],
            "npmi_diff": (mut["diagnostics"]["npmi"] or float("nan"))
            - (ref["diagnostics"]["npmi"] or float("nan")),
            "jaccard_matched": jaccard_match(ref_kw, mut_kw)}


def f7_metrics(ref: dict, mut: dict) -> dict:
    topics_tie, words_tie, rank_changed_pos, topics_rank_changed, n_pos = 0, 0, 0, 0, 0
    for t, lst in mut["reported"]["weights"].items():
        ws = [w for _, w in lst]
        c = Counter(ws)
        tied = sum(v for v in c.values() if v > 1)
        words_tie += tied
        topics_tie += tied > 0
        a, b = ref["reported"]["ranking"][t], mut["reported"]["ranking"][t]
        diff = sum(x != y for x, y in zip(a, b))
        rank_changed_pos += diff
        topics_rank_changed += diff > 0
        n_pos += len(a)
    k = len(mut["reported"]["weights"])
    return {"topics_with_tie": topics_tie / k, "words_in_tie": words_tie / n_pos,
            "rank_positions_changed": rank_changed_pos / n_pos,
            "topics_rank_changed": topics_rank_changed / k}


# ------------------------------------------------------------------ F4
def f4_doc(run: dict) -> dict:
    s = np.array([np.nan if v is None else v for v in run["diagnostics"]["scores"]], float)
    return {"s": s, "m": np.array(run["diagnostics"]["n_matched"]),
            "t": np.array(run["diagnostics"]["n_tokens"]),
            "g": np.array(run["diagnostics"]["gold"])}


def f4_stats(d: dict, idx) -> dict:
    s, m, t, g = d["s"][idx], d["m"][idx], d["t"][idx], d["g"][idx]
    ok = ~np.isnan(s)
    pred = (s > 0).astype(int)
    pos, neg = s[ok & (g == 1)], s[ok & (g == 0)]
    if len(pos) > 1 and len(neg) > 1:
        sp = math.sqrt(((len(pos) - 1) * pos.var(ddof=1) + (len(neg) - 1) * neg.var(ddof=1))
                       / (len(pos) + len(neg) - 2))
        dval = float((pos.mean() - neg.mean()) / sp) if sp > 0 else float("nan")
    else:
        dval = float("nan")
    cov = m > 0
    return {"coverage_docs": float(cov.mean()), "token_match_rate": float(m.sum() / max(t.sum(), 1)),
            "mean_sentiment": float(s[ok].mean()) if ok.any() else float("nan"),
            "accuracy_reported": float((pred[ok] == g[ok]).mean()) if ok.any() else float("nan"),
            "accuracy_all_docs": float(((s > 0) & (g == 1) | (s < 0) & (g == 0)).mean()),
            "accuracy_covered": float((pred[cov] == g[cov]).mean()) if cov.any() else float("nan"),
            "cohens_d": dval}


def f4_metrics(ref: dict, mut: dict, boot: bool) -> dict:
    dr, dm = f4_doc(ref), f4_doc(mut)
    n = len(dr["s"])
    full = np.arange(n)
    sr, sm = f4_stats(dr, full), f4_stats(dm, full)
    out = {"ref": sr, "mut": sm, "diff": {k: sm[k] - sr[k] for k in sr}}
    if boot:
        rng = np.random.default_rng(BOOT_SEED)
        draws = defaultdict(list)
        for _ in range(B):
            idx = rng.integers(0, n, n)
            a, b = f4_stats(dr, idx), f4_stats(dm, idx)
            for k in a:
                if not (math.isnan(a[k]) or math.isnan(b[k])):
                    draws[k].append(b[k] - a[k])
        out["diff_ci"] = {k: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
                          for k, v in draws.items()}
    return out


# ------------------------------------------------------------------ F9
def topic_dist(run: dict) -> dict:
    sizes = np.array(run["diagnostics"]["sizes"], float)
    p = sizes / sizes.sum() if sizes.sum() else sizes
    ent = float(-(p[p > 0] * np.log(p[p > 0])).sum()) if sizes.size else float("nan")
    return {"n_topics": run["reported"]["n_topics"], "outlier_share": run["reported"]["outlier_share"],
            "largest_topic_share": float(sizes.max() / len(run["diagnostics"]["assigned"]))
            if sizes.size else None,
            "size_entropy_norm": ent / math.log(len(sizes)) if len(sizes) > 1 else None,
            "npmi": run["diagnostics"]["npmi"]}


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=list(GRIDS), required=True)
    ap.add_argument("--no-boot", action="store_true")
    args = ap.parse_args()
    boot = not args.no_boot
    n = GRIDS[args.stage]["n"]
    runs, jobs = load_runs(args.stage)
    per_run, effects = [], defaultdict(list)
    detect = defaultdict(lambda: defaultdict(list))  # variant -> check -> [flags]
    false_alarm = defaultdict(list)  # script -> [any flag]
    fa_by_check = defaultdict(list)
    sens = []  # pre-specified sensitivity thresholds for I3 / I4

    for (script, ck), variants in sorted(runs.items()):
        ref = variants.get("REF")
        cfg = dict(ck)
        for variant, run in sorted(variants.items()):
            chk = run["checks"]
            row = {"stage": args.stage, "script": script, "variant": variant,
                   "fault": FAULT_OF.get(variant, "REF"), **cfg,
                   "returncode": run["_job"].get("returncode", 0),
                   "seconds": run["_job"].get("seconds"),
                   "changed_vs_ref": None if ref is None or variant == "REF"
                   else not same_reported(ref, run)}
            for c, v in chk.items():
                row[f"{c}_flag"] = v["flag"]
                row[f"{c}_value"] = v["value"]
                for s in ("flag_lo", "flag_hi"):
                    if s in v:
                        row[f"{c}_{s}"] = v[s]
            anyflag = any(v["flag"] for v in chk.values())
            row["any_check_flag"] = anyflag
            for c in ("I3", "I4"):
                if c in chk:
                    sens.append({"check": c, "script": script, "variant": variant, "cfg": cfg,
                                 "value": chk[c]["value"], "flag_lo": chk[c]["flag_lo"],
                                 "flag": chk[c]["flag"], "flag_hi": chk[c]["flag_hi"],
                                 "changed_vs_ref": row["changed_vs_ref"]})
            if variant == "REF":
                false_alarm[script].append(anyflag)
                for c, v in chk.items():
                    fa_by_check[c].append(v["flag"])
                    for s in ("flag_lo", "flag_hi"):
                        if s in v:
                            fa_by_check[f"{c}_{s}"].append(v[s])
            else:
                tc = TARGET_CHECK[variant]
                detect[variant]["any"].append(anyflag)
                detect[variant]["target"].append(chk[tc]["flag"])
                if row["changed_vs_ref"]:
                    detect[variant]["any_changed_only"].append(anyflag)
                for s in ("flag_lo", "flag_hi"):
                    if s in chk[tc]:
                        detect[variant][f"target_{s}"].append(chk[tc][s])
            # ---- effects
            m = None
            if variant != "REF" and ref is not None:
                if variant in ("F1g", "F1b"):
                    m = f1_metrics(run, boot)
                elif variant == "F2":
                    m = f2_metrics(ref, run, n, boot)
                elif variant.startswith("F3"):
                    m = f3_metrics(ref, run)
                elif variant.startswith("F4"):
                    m = f4_metrics(ref, run, boot)
                elif variant == "F5":
                    m = f5_metrics(ref, run, n, boot)
                elif variant == "F6":
                    p = np.array(run["reported"]["pvalues"])
                    m = {"share_p0": float((p == 0).mean()), "any_p0": bool((p == 0).any()),
                         "ref_min_p": float(min(ref["reported"]["pvalues"]))}
                elif variant == "F7":
                    m = f7_metrics(ref, run)
                elif variant == "F8":
                    m = {"pixel_std_ref": ref["checks"]["I8"]["value"],
                         "pixel_std_mut": run["checks"]["I8"]["value"]}
                elif variant == "F9":
                    m = {"ref": topic_dist(ref), "mut": topic_dist(run)}
            if m is not None:
                effects[variant].append({"cfg": cfg, **m})
                flat = {k: v for k, v in m.items() if isinstance(v, (int, float, bool))}
                row.update({f"m_{k}": v for k, v in flat.items()})
            per_run.append(row)

    # ---- RQ3 summaries
    rq3 = {"detection": {}, "false_alarm": {}, "false_alarm_by_check": {}}
    for variant, d in sorted(detect.items()):
        rq3["detection"][variant] = {k: {"k": int(sum(v)), "n": len(v), "rate_ci": wilson(sum(v), len(v))}
                                     for k, v in d.items()}
    allfa = [x for v in false_alarm.values() for x in v]
    rq3["false_alarm"]["all_reference_runs"] = {"k": int(sum(allfa)), "n": len(allfa),
                                                "rate_ci": wilson(sum(allfa), len(allfa))}
    for s, v in false_alarm.items():
        rq3["false_alarm"][s] = {"k": int(sum(v)), "n": len(v), "rate_ci": wilson(sum(v), len(v))}
    for c, v in sorted(fa_by_check.items()):
        rq3["false_alarm_by_check"][c] = {"k": int(sum(v)), "n": len(v),
                                          "rate_ci": wilson(sum(v), len(v))}
    rq3["sensitivity_runs"] = sens
    sens_tab = {}
    for c in ("I3", "I4"):
        for v in sorted({s["variant"] for s in sens if s["check"] == c}):
            xs = [s for s in sens if s["check"] == c and s["variant"] == v]
            sens_tab[f"{c}|{v}"] = {lab: {"k": sum(s[key] for s in xs), "n": len(xs),
                                         "rate_ci": wilson(sum(s[key] for s in xs), len(xs))}
                                   for lab, key in (("lo", "flag_lo"), ("primary", "flag"),
                                                    ("hi", "flag_hi"))}
    rq3["sensitivity_summary"] = sens_tab
    nonzero = [r for r in per_run if r["returncode"] != 0]
    expected = sum(1 for j in jobs.values())
    rq3["completion"] = {"runs_with_output": len(per_run), "jobs_logged": expected,
                         "nonzero_returncode": len(nonzero),
                         "mutant_runs_completed": sum(1 for r in per_run if r["variant"] != "REF"
                                                      and r["returncode"] == 0)}
    lint_path = common.RESULTS / "lint.json"
    if lint_path.exists():
        lint = json.loads(lint_path.read_text(encoding="utf-8"))
        rq3["lint"] = {mid: {t: {k: v[k] for k in ("n_messages", "n_messages_ref", "hit",
                                                     "new_hit", "semantic_new_hit")}
                             for t, v in e["tools"].items()} for mid, e in lint["mutants"].items()}

    # ---- RQ2 aggregation over seeds
    agg = {}
    for variant, lst in effects.items():
        groups = defaultdict(list)
        for e in lst:
            key = tuple((k, v) for k, v in sorted(e["cfg"].items()) if k != "seed")
            groups[key].append(e)
        agg[variant] = []
        for key, es in groups.items():
            entry = {"cfg": dict(key), "n_seeds": len(es)}
            numeric = {k for e in es for k, v in e.items() if isinstance(v, (int, float))
                       and not isinstance(v, bool)}
            for k in sorted(numeric):
                entry[k] = med_iqr([e.get(k) for e in es])
            if variant.startswith("F4") or variant == "F9":
                entry["detail"] = [dict(e) for e in es]
            elif len(es) == 1:
                entry["detail"] = {k: v for k, v in es[0].items() if k != "cfg"}
            agg[variant].append(entry)

    # ---- noise floor for F3: matched Jaccard between reference LDA runs with different seeds
    by_ck = defaultdict(dict)
    for (script, ck), variants in runs.items():
        if script == "lda_topics" and "REF" in variants:
            c = dict(ck)
            by_ck[(c["corpus"], c["k"])][c["seed"]] = [r["keywords"] for r in
                                                       variants["REF"]["reported"]["rows"]]
    baseline = []
    for (corpus, k), seeds in sorted(by_ck.items()):
        ss = sorted(seeds)
        vals = [jaccard_match(seeds[a], seeds[b]) for i, a in enumerate(ss) for b in ss[i + 1:]]
        baseline.append({"cfg": {"corpus": corpus, "k": k}, "n_pairs": len(vals),
                         "jaccard_ref_vs_ref_other_seed": med_iqr(vals)})
    agg["F3_seed_baseline"] = baseline

    summary = {"stage": args.stage, "grid": GRIDS[args.stage], "bootstrap_reps": B if boot else 0,
               "rq2_effects": agg, "rq3": rq3}
    pre = "pilot_" if args.stage == "pilot" else ""
    out_json = common.RESULTS / f"{pre}summary.json"
    out_json.write_text(json.dumps(common.to_jsonable(summary), indent=1, ensure_ascii=False),
                        encoding="utf-8")
    keys = sorted({k for r in per_run for k in r}, key=lambda k: (k not in (
        "stage", "script", "variant", "fault"), k))
    with open(common.RESULTS / f"{pre}per_run.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in per_run:
            w.writerow(r)
    import tables  # noqa: PLC0415

    md = tables.render(summary)
    name = "tables_pilot.md" if args.stage == "pilot" else "tables.md"
    (common.RESULTS / name).write_text(md, encoding="utf-8")
    print(f"wrote {out_json.name}, {pre}per_run.csv ({len(per_run)} rows), {name}")


if __name__ == "__main__":
    main()
