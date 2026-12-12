"""Review R1 (post-hoc) analyses, items 1, 2 and 5: run manifest, F4 sentiment re-analysis,
detection summaries and the exploratory checks I4a / I4b.

Usage: python r1_analyses.py   -> results/r1/{experiment_manifest.csv, manifest_breakdown.csv,
                                   f4_revision.csv, f4_revision.json, detection_r1.json,
                                   i4ab_posthoc.csv}
Inputs only: results/main/runs/*/*.json, results/main/jobs.jsonl, data/samples (for I4a).
"""
from __future__ import annotations

import csv
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import common  # noqa: E402
from analyze import FAULT_OF, cfg_key, read_jsonl, same_reported, wilson  # noqa: E402

OUT = common.RESULTS / "r1"
OUT.mkdir(parents=True, exist_ok=True)
ROOT = common.RESULTS / "main"
B, SEED = 1000, 2026

MODEL_OF = {"lda_topics": "LDA (gensim)", "bertopic_topics": "BERTopic",
            "term_share": "term-share table (CountVectorizer)",
            "term_count": "term-count table", "lexicon_sentiment": "lexicon sentiment",
            "perm_test": "permutation test", "figure": "bar chart (matplotlib)"}
NO_ABOVE = {"F3_005": "0.05", "F3_010": "0.1", "F3_020": "0.2"}


def sens_any(chk: dict) -> bool:
    """Any check flags at the pre-specified more sensitive thresholds (I3 10%, I4 40%)."""
    out = []
    for c, v in chk.items():
        if c == "I3":
            out.append(v["flag_lo"])
        elif c == "I4":
            out.append(v["flag_hi"])
        else:
            out.append(v["flag"])
    return any(out)


# ------------------------------------------------------------------ item 1: manifest
def load_all():
    jobs = {}
    for r in read_jsonl(ROOT / "jobs.jsonl"):
        jobs[str(Path(r["out"]))] = r
    runs = defaultdict(dict)
    for f in sorted((ROOT / "runs").glob("*/*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        d["_file"] = f
        d["_job"] = jobs.get(str(f))
        runs[(f.parent.name, cfg_key(d["config"]))][f.name.split("__")[0]] = d
    return runs, jobs


def manifest(runs) -> list[dict]:
    rows = []
    for (script, ck), variants in sorted(runs.items()):
        cfg = dict(ck)
        ref = variants.get("REF")
        for variant, run in sorted(variants.items()):
            rid = f"{script}/{run['_file'].stem}"
            params = [f"{k}={v}" for k, v in cfg.items() if k not in ("corpus", "seed")]
            if variant in NO_ABOVE:
                params.append(f"no_above={NO_ABOVE[variant]}")
            job = run["_job"]
            if job is None:
                status = "completed (output file present; job-log record lost, see D8)"
            elif job["returncode"] == 0:
                status = "completed (returncode 0)"
            else:
                status = f"failed (returncode {job['returncode']})"
            model = MODEL_OF[script]
            if script == "lexicon_sentiment":
                model += f" ({cfg['lexicon']})"
            if script == "bertopic_topics":
                model += f" ({run['reported']['embedding_model']})"
            is_ref = variant == "REF"
            rows.append({
                "run_id": rid, "fault_id": "REF" if is_ref else FAULT_OF[variant],
                "mutant_id": "" if is_ref else variant, "script": script,
                "corpus": cfg["corpus"], "model": model, "seed": cfg.get("seed", ""),
                "parameter": "; ".join(params),
                "reference_id": "" if is_ref else f"{script}/REF__{run['_file'].stem.split('__')[1]}",
                "execution_status": status,
                "output_changed": "" if is_ref else (not same_reported(ref, run)),
                "invariant_detected_primary": any(v["flag"] for v in run["checks"].values()),
                "invariant_detected_sensitive": sens_any(run["checks"]),
                "checks_run": "+".join(sorted(run["checks"])),
                "seconds": job["seconds"] if job else "",
            })
    return rows


def breakdown(rows) -> list[dict]:
    order = ["bertopic_topics", "lda_topics", "term_share", "term_count", "lexicon_sentiment",
             "perm_test", "figure"]
    desc = {
        "bertopic_topics": "2 corpora (20NG, NSMC) x 3 seeds x 3 variants (REF, F1b, F9)",
        "lda_topics": "3 corpora x 2 k (10, 20) x 5 seeds x 6 variants (REF, F1g, F7, F3 x 3)",
        "term_share": "3 corpora x 4 m (100, 300, 1000, 5000) x 2 variants (REF, F2)",
        "term_count": "3 corpora x 2 variants (REF, F5); deterministic, no seed",
        "lexicon_sentiment": "3 corpus/lexicon pairs (NSMC/KNU, IMDB/VADER, IMDB/Hu-Liu) x "
                             "4 variants (REF, F4a, F4b, F4ab); deterministic",
        "perm_test": "3 corpora x 2 n_perm (100, 1000) x 5 seeds x 2 variants (REF, F6)",
        "figure": "3 corpora x 2 variants (REF, F8); deterministic",
    }
    out = []
    for s in order:
        rs = [r for r in rows if r["script"] == s]
        muts = Counter(r["mutant_id"] for r in rs if r["mutant_id"])
        out.append({"script": s, "design": desc[s], "reference_runs": sum(1 for r in rs
                                                                          if not r["mutant_id"]),
                    "mutant_runs": sum(muts.values()), "total_runs": len(rs),
                    "mutant_runs_by_id": "; ".join(f"{k} {v}" for k, v in sorted(muts.items()))})
    out.append({"script": "TOTAL", "design": "", "reference_runs": sum(o["reference_runs"]
                                                                       for o in out),
                "mutant_runs": sum(o["mutant_runs"] for o in out),
                "total_runs": sum(o["total_runs"] for o in out), "mutant_runs_by_id": ""})
    return out


# ------------------------------------------------------------------ item 2: F4
def f4_arrays(run):
    d = run["diagnostics"]
    s = np.array([np.nan if v is None else v for v in d["scores"]], float)
    return s, np.array(d["n_matched"]), np.array(d["gold"])


def cohen_d(s, g):
    pos, neg = s[g == 1], s[g == 0]
    if len(pos) < 2 or len(neg) < 2:
        return float("nan")
    sp = math.sqrt(((len(pos) - 1) * pos.var(ddof=1) + (len(neg) - 1) * neg.var(ddof=1))
                   / (len(pos) + len(neg) - 2))
    return float((pos.mean() - neg.mean()) / sp) if sp > 0 else float("nan")


def f4_pair_stats(ref, var, idx):
    """All item-2 metrics for one (reference, variant) pair on resampled document ids."""
    sr, mr, g = ref[0][idx], ref[1][idx], ref[2][idx]
    sv, mv = var[0][idx], var[1][idx]
    out = {}
    for lab, s, m in (("ref", sr, mr), ("var", sv, mv)):
        scored = ~np.isnan(s)
        cov = m > 0
        pred = (s > 0).astype(int)  # pipeline rule: score 0 -> negative
        out[f"{lab}_coverage"] = float(cov.mean())
        out[f"{lab}_scored_share"] = float(scored.mean())
        out[f"{lab}_acc_conditional"] = float((pred[scored] == g[scored]).mean())
        out[f"{lab}_correct_and_covered"] = float(((pred == g) & cov).mean())
    common_m = (mr > 0) & (mv > 0)       # primary: >=1 lexicon match under both
    common_s = ~np.isnan(sr) & ~np.isnan(sv)  # alternative: a score under both
    for tag, cs in (("cs", common_m), ("cs_scored", common_s)):
        out[f"n_{tag}"] = int(cs.sum())
        for lab, s in (("ref", sr), ("var", sv)):
            pred = (s[cs] > 0).astype(int)
            out[f"{lab}_acc_{tag}"] = float((pred == g[cs]).mean()) if cs.any() else float("nan")
            out[f"{lab}_d_{tag}"] = cohen_d(s[cs], g[cs])
    return out


DIFF_KEYS = ["coverage", "acc_conditional", "acc_cs", "acc_cs_scored", "correct_and_covered",
             "d_cs", "d_cs_scored"]


def f4_revision(runs):
    rows = []
    for (script, ck), variants in sorted(runs.items()):
        if script != "lexicon_sentiment":
            continue
        cfg = dict(ck)
        ref = f4_arrays(variants["REF"])
        n = len(ref[0])
        sr = ref[0]
        zero_cov = int(((sr == 0) & (ref[1] > 0)).sum())
        for v in ("F4a", "F4b", "F4ab"):
            var = f4_arrays(variants[v])
            assert np.array_equal(var[2], ref[2])
            point = f4_pair_stats(ref, var, np.arange(n))
            rng = np.random.default_rng(SEED)
            draws = defaultdict(list)
            for _ in range(B):
                idx = rng.integers(0, n, n)
                st = f4_pair_stats(ref, var, idx)
                for k in DIFF_KEYS:
                    a, b = st[f"ref_{k}"], st[f"var_{k}"]
                    if not (math.isnan(a) or math.isnan(b)):
                        draws[k].append(b - a)
            row = {"corpus": cfg["corpus"], "lexicon": cfg["lexicon"], "variant": v, "n_docs": n,
                   "ref_covered_docs_with_score_exactly_0": zero_cov,
                   "var_docs_with_score_exactly_0": int((var[0] == 0).sum()), **point}
            for k in DIFF_KEYS:
                row[f"diff_{k}"] = point[f"var_{k}"] - point[f"ref_{k}"]
                lo, hi = (np.percentile(draws[k], [2.5, 97.5]) if draws[k] else (np.nan, np.nan))
                row[f"diff_{k}_lo"], row[f"diff_{k}_hi"] = float(lo), float(hi)
                row[f"diff_{k}_boot_n"] = len(draws[k])
            rows.append(row)
    return rows


# ------------------------------------------------------------------ item 5: I4a / I4b
CONTENT_TAGS = {"ref": {"ko": ("NNG", "NNP", "VV", "VA", "XR", "MAG"), "en": ("NN", "JJ", "VB", "RB")},
                "noun": {"ko": ("NNG", "NNP"), "en": ("NN",)}}
NOUN = {"ko": ("NNG", "NNP"), "en": ("NN",)}
I4A_THRESHOLD = 0.8  # post-hoc, exploratory; tunable


def lookup(morphs, lex, lang, tags=None):
    hits = []
    for form, tag in morphs:
        if tags is not None and not tag.startswith(tags):
            continue
        for key in common.lexicon_keys(form, tag, lang):
            if key in lex:
                hits.append(tag)
                break
    return hits


def i4ab(runs):
    rows = []
    cache = {}
    for (script, ck), variants in sorted(runs.items()):
        if script != "lexicon_sentiment":
            continue
        cfg = dict(ck)
        lang = common.CORPUS_LANG[cfg["corpus"]]
        key = (cfg["corpus"], cfg["lexicon"])
        if key not in cache:
            docs = common.load_sample(cfg["corpus"], 5000)
            lex = common.load_lexicon(cfg["lexicon"])
            cache[key] = {
                "all": [lookup(d["morphs"], lex, lang) for d in docs],
                "ref": [lookup(d["morphs"], lex, lang, CONTENT_TAGS["ref"][lang]) for d in docs],
                "noun": [lookup(d["morphs"], lex, lang, CONTENT_TAGS["noun"][lang]) for d in docs]}
        c = cache[key]
        all_hits = sum(len(h) for h in c["all"])
        for v, run in sorted(variants.items()):
            s, m, _ = f4_arrays(run)
            tagset = "noun" if v in ("F4a", "F4ab") else "ref"
            recount = [len(h) for h in c[tagset]]
            consistent = recount == list(m)
            matched_tags = [t for h in c[tagset] for t in h]
            noun_share = (sum(t.startswith(NOUN[lang]) for t in matched_tags)
                          / max(len(matched_tags), 1))
            ratio = int(m.sum()) / all_hits
            unmatched = m == 0
            n_unm_numeric = int((~np.isnan(s[unmatched])).sum())
            rows.append({
                "corpus": cfg["corpus"], "lexicon": cfg["lexicon"], "variant": v,
                "pipeline_matched_tokens": int(m.sum()), "all_pos_matched_tokens": all_hits,
                "I4a_value_matched_ratio": ratio, "I4a_flag": ratio < I4A_THRESHOLD,
                "noun_share_of_matched_tokens": noun_share,
                "recount_equals_run_n_matched": consistent,
                "unmatched_docs": int(unmatched.sum()),
                "unmatched_docs_with_numeric_score": n_unm_numeric,
                "I4b_flag": n_unm_numeric > 0,
                "I4_primary_flag": run["checks"]["I4"]["flag"],
                "I4_value_coverage": run["checks"]["I4"]["value"]})
    return rows


# ------------------------------------------------------------------ item 5: detection
def detection(rows):
    refs = [r for r in rows if r["fault_id"] == "REF"]
    muts = [r for r in rows if r["fault_id"] != "REF"]
    out = {"false_alarm": {}, "run_level": {}, "by_mutant": {}, "by_fault_type": {}}
    for lab in ("primary", "sensitive"):
        k = sum(r[f"invariant_detected_{lab}"] for r in refs)
        out["false_alarm"][lab] = {"k": k, "n": len(refs), "wilson95": wilson(k, len(refs))}
    changed = [r for r in muts if r["output_changed"]]
    for lab in ("primary", "sensitive"):
        for sub, rs in (("all_mutant_runs", muts), ("output_changed_runs", changed)):
            k = sum(r[f"invariant_detected_{lab}"] for r in rs)
            out["run_level"][f"{lab}|{sub}"] = {"k": k, "n": len(rs), "wilson95": wilson(k, len(rs))}
    out["output_unchanged_mutant_runs"] = {
        mid: n for mid, n in sorted(Counter(r["mutant_id"] for r in muts
                                            if not r["output_changed"]).items())}
    for key, field in (("by_mutant", "mutant_id"), ("by_fault_type", "fault_id")):
        for g in sorted({r[field] for r in muts}):
            rs = [r for r in muts if r[field] == g]
            ch = [r for r in rs if r["output_changed"]]
            e = {"runs": len(rs), "output_changed": len(ch)}
            for lab in ("primary", "sensitive"):
                e[f"{lab}_k"] = sum(r[f"invariant_detected_{lab}"] for r in rs)
                e[f"{lab}_changed_k"] = sum(r[f"invariant_detected_{lab}"] for r in ch)
                e[f"{lab}_any_run_detected"] = e[f"{lab}_k"] > 0
                e[f"{lab}_all_changed_runs_detected"] = e[f"{lab}_changed_k"] == len(ch)
            out[key][g] = e
    for lab in ("primary", "sensitive"):
        ft = out["by_fault_type"]
        out[f"fault_types_detected_any_run|{lab}"] = sum(v[f"{lab}_any_run_detected"]
                                                         for v in ft.values())
        out[f"fault_types_all_changed_runs_detected|{lab}"] = sum(
            v[f"{lab}_all_changed_runs_detected"] for v in ft.values())
        out[f"fault_types_all_runs_detected|{lab}"] = sum(v[f"{lab}_k"] == v["runs"]
                                                          for v in ft.values())
    return out


def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def main():
    runs, jobs = load_all()
    rows = manifest(runs)
    write_csv(common.RESULTS / "experiment_manifest.csv", rows)
    bd = breakdown(rows)
    write_csv(OUT / "manifest_breakdown.csv", bd)
    f4 = f4_revision(runs)
    write_csv(OUT / "f4_revision.csv", f4)
    ia = i4ab(runs)
    write_csv(OUT / "i4ab_posthoc.csv", ia)
    det = detection(rows)
    lost = [r["run_id"] for r in rows if r["execution_status"].startswith("completed (output")]
    res = {"n_runs": len(rows), "jobs_logged": len(jobs), "lost_job_records": lost,
           "breakdown": bd, "detection": det, "f4": f4, "i4ab": ia,
           "wilson_upper_0_of_87": wilson(0, 87)[2]}
    (OUT / "r1_core.json").write_text(json.dumps(common.to_jsonable(res), indent=1,
                                                 ensure_ascii=False), encoding="utf-8")
    print(json.dumps(common.to_jsonable({k: res[k] for k in ("n_runs", "jobs_logged",
                                                             "lost_job_records",
                                                             "wilson_upper_0_of_87")})))
    for b in bd:
        print(b)
    print(json.dumps(common.to_jsonable(det), indent=0)[:6000])


if __name__ == "__main__":
    main()
