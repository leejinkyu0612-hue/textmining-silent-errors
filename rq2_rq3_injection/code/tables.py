"""Render summary.json into markdown tables (used by analyze.py)."""
from __future__ import annotations


def f(x, d=3):
    if x is None:
        return "NA"
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, (int,)) and not isinstance(x, bool):
        return str(x)
    try:
        return f"{x:.{d}f}"
    except (TypeError, ValueError):
        return str(x)


def mi(e, k, d=3):
    """median [q1, q3] (or single value when one seed)."""
    v = e.get(k)
    if v is None:
        return "NA"
    if v.get("n", 0) <= 1:
        return f(v.get("median"), d)
    return f"{f(v['median'], d)} [{f(v['q1'], d)}, {f(v['q3'], d)}]"


def ci(c, d=3):
    return "NA" if not c or c[0] is None else f"[{f(c[0], d)}, {f(c[1], d)}]"


def cfgs(e, *keys):
    return " ".join(f"{k}={e['cfg'][k]}" for k in keys if k in e["cfg"])


def render(s: dict) -> str:
    out = [f"# Fault-injection results ({s['stage']})", "",
           f"Grid: `{s['grid']}`; bootstrap reps: {s['bootstrap_reps']} (document resampling, "
           "seed 2026). Values over seeds are median [Q1, Q3].", ""]
    E = s["rq2_effects"]

    out += ["## RQ2: effect of each injected fault", ""]
    out += ["### F1 topic-id off-by-one", "",
            "Mean absolute share error: point estimate, median [Q1, Q3] over seeds "
            "(no bootstrap CI, by decision).", "",
            "| model | corpus | k | rows | rows with keywords from another topic | "
            "mean abs. diff. in displayed doc share | Spearman rho displayed vs true "
            "size | most-negative topic agrees |", "|---|---|---|---|---|---|---|---|"]
    for v, name in (("F1g", "LDA (gensim)"), ("F1b", "BERTopic")):
        for e in E.get(v, []):
            det = e.get("detail", {})
            out.append(f"| {name} | {e['cfg'].get('corpus')} | {e['cfg'].get('k', '-')} | "
                       f"{mi(e, 'rows', 0)} | {mi(e, 'row_mismatch_share')} | "
                       f"{mi(e, 'share_mad')} | "
                       f"{mi(e, 'size_spearman')} | {mi(e, 'most_negative_agree')} |")
    out += ["", "### F2 truncated-vocabulary denominator (top-20 term shares)", "",
            "| corpus | m | inflation ratio median (min-max) | 95% CI | in-vocabulary token "
            "share |", "|---|---|---|---|---|"]
    for e in sorted(E.get("F2", []), key=lambda e: (e["cfg"]["corpus"], e["cfg"]["m"])):
        det = e.get("detail", {})
        out.append(f"| {e['cfg']['corpus']} | {e['cfg']['m']} | {mi(e, 'inflation_median')} "
                   f"({mi(e, 'inflation_min')}-{mi(e, 'inflation_max')}) | "
                   f"{ci(det.get('inflation_ci'))} | {mi(e, 'vocab_token_coverage')} |")
    out += ["", "### F3 aggressive document-frequency filter (reference no_above=0.5)", "",
            "| corpus | k | no_above | ref top-10 words removed | vocab ref -> mut | NPMI ref | "
            "NPMI mut | matched Jaccard |", "|---|---|---|---|---|---|---|---|"]
    for v, na in (("F3_005", 0.05), ("F3_010", 0.1), ("F3_020", 0.2)):
        for e in E.get(v, []):
            out.append(f"| {e['cfg']['corpus']} | {e['cfg']['k']} | {na} | "
                       f"{mi(e, 'ref_top10_removed')} | {mi(e, 'vocab_ref', 0)} -> "
                       f"{mi(e, 'vocab_mut', 0)} | {mi(e, 'npmi_ref')} | {mi(e, 'npmi_mut')} | "
                       f"{mi(e, 'jaccard_matched')} |")
    out += ["", "Noise floor (reference vs reference with another seed, matched Jaccard): " + (
        "; ".join(f"{e['cfg']['corpus']} k={e['cfg']['k']}: "
                  f"{mi(e, 'jaccard_ref_vs_ref_other_seed')} ({e['n_pairs']} pairs)"
                  for e in E.get("F3_seed_baseline", []) if e["n_pairs"]) or
        "needs >= 2 seeds (main run)")]
    out += ["", "### F4 lexicon-tokenizer mismatch (a) and unmatched-as-zero (b)", "",
            "F4a = noun-only lookup; F4b = unmatched docs scored 0; F4ab = both. "
            "'reported' accuracy = what the script prints (docs with a non-missing score).", "",
            "| corpus/lexicon | variant | doc coverage | token match rate | mean sentiment "
            "(diff, 95% CI) | accuracy reported (diff, 95% CI) | accuracy all docs | accuracy "
            "covered | Cohen's d (diff, 95% CI) |", "|---|---|---|---|---|---|---|---|---|"]
    for v in ("F4a", "F4b", "F4ab"):
        for e in E.get(v, []):
            det = e.get("detail") or {}
            if isinstance(det, list):
                det = det[0]
            r, m, dci = det.get("ref", {}), det.get("mut", {}), det.get("diff_ci", {})
            dd = det.get("diff", {})
            lab = f"{e['cfg']['corpus']}/{e['cfg']['lexicon']}"
            if v == "F4a":
                out.append(f"| {lab} | REF | {f(r.get('coverage_docs'))} | "
                           f"{f(r.get('token_match_rate'))} | {f(r.get('mean_sentiment'))} | "
                           f"{f(r.get('accuracy_reported'))} | {f(r.get('accuracy_all_docs'))} | "
                           f"{f(r.get('accuracy_covered'))} | {f(r.get('cohens_d'))} |")
            out.append(
                f"| {lab} | {v} | {f(m.get('coverage_docs'))} | {f(m.get('token_match_rate'))}"
                f" | {f(m.get('mean_sentiment'))} ({f(dd.get('mean_sentiment'))}, "
                f"{ci(dci.get('mean_sentiment'))}) | {f(m.get('accuracy_reported'))} "
                f"({f(dd.get('accuracy_reported'))}, {ci(dci.get('accuracy_reported'))}) | "
                f"{f(m.get('accuracy_all_docs'))} | {f(m.get('accuracy_covered'))} | "
                f"{f(m.get('cohens_d'))} ({f(dd.get('cohens_d'))}, {ci(dci.get('cohens_d'))}) |")
    out += ["", "### F5 substring vs token matching (top-50 terms)", "",
            "| corpus | overcount ratio median [Q1, Q3] | max | aggregate ratio (95% CI) | "
            "terms with ratio > 1.05 |", "|---|---|---|---|---|"]
    for e in E.get("F5", []):
        d = e.get("detail", {})
        out.append(f"| {e['cfg']['corpus']} | {f(d.get('overcount_median'))} "
                   f"[{f(d.get('overcount_q1'))}, {f(d.get('overcount_q3'))}] | "
                   f"{f(d.get('overcount_max'))} | {f(d.get('aggregate_ratio'))} "
                   f"{ci(d.get('aggregate_ratio_ci'))} | {f(d.get('share_terms_over_1.05'))} |")
    out += ["", "### F6 permutation p-value without +1 (20 term tests per run)", "",
            "| corpus | n_perm | share of reported p = 0 | reference minimum p |",
            "|---|---|---|---|"]
    for e in sorted(E.get("F6", []), key=lambda e: (e["cfg"]["corpus"], e["cfg"]["n_perm"])):
        out.append(f"| {e['cfg']['corpus']} | {e['cfg']['n_perm']} | {mi(e, 'share_p0')} | "
                   f"{mi(e, 'ref_min_p', 4)} |")
    out += ["", "### F7 weights parsed from print_topics strings (3 decimals)", "",
            "| corpus | k | topics with a tie | words in a tie | rank positions changed | "
            "topics with rank change |", "|---|---|---|---|---|---|"]
    for e in E.get("F7", []):
        out.append(f"| {e['cfg']['corpus']} | {e['cfg']['k']} | {mi(e, 'topics_with_tie')} | "
                   f"{mi(e, 'words_in_tie')} | {mi(e, 'rank_positions_changed')} | "
                   f"{mi(e, 'topics_rank_changed')} |")
    out += ["", "### F8 show() before savefig() (inline backend)", "",
            "| corpus | pixel std reference | pixel std mutant |", "|---|---|---|"]
    for e in E.get("F8", []):
        out.append(f"| {e['cfg']['corpus']} | {mi(e, 'pixel_std_ref', 1)} | "
                   f"{mi(e, 'pixel_std_mut', 1)} |")
    out += ["", "### F9 English-only embedding model", "",
            "| corpus | seed | variant | topics | outlier share | largest topic share | "
            "normalized size entropy | NPMI |", "|---|---|---|---|---|---|---|---|"]
    for e in E.get("F9", []):
        dets = e.get("detail")
        dets = dets if isinstance(dets, list) else [dets]
        for d in dets:
            for lab in ("ref", "mut"):
                x = d[lab]
                out.append(f"| {e['cfg']['corpus']} | {d.get('cfg', {}).get('seed', '')} | "
                           f"{'REF' if lab == 'ref' else 'F9'} | {x['n_topics']} | "
                           f"{f(x['outlier_share'])} | {f(x['largest_topic_share'])} | "
                           f"{f(x['size_entropy_norm'])} | {f(x['npmi'])} |")

    R = s["rq3"]
    out += ["", "## RQ3: detection", "", f"Completion: `{R['completion']}`", "",
            "### Invariant checks: detection rate per mutant (Wilson 95% CI)", "",
            "Detection is reported over all mutant runs and, separately, over runs whose "
            "reported output differs from the reference (non-equivalent runs).", "",
            "| mutant | any check flags | target check flags | target check, lower / upper "
            "sensitivity | any check, runs where output changed |", "|---|---|---|---|---|"]
    for v, d in R["detection"].items():
        def w(key):
            x = d.get(key)
            if not x:
                return "NA"
            p, lo, hi = x["rate_ci"]
            return f"{x['k']}/{x['n']} = {f(p, 2)} [{f(lo, 2)}, {f(hi, 2)}]"
        out.append(f"| {v} | {w('any')} | {w('target')} | {w('target_flag_lo')} / "
                   f"{w('target_flag_hi')} | {w('any_changed_only')} |")
    thr = {"I3": ("10%", "20%", "30%", "removed share >"),
           "I4": ("20%", "30%", "40%", "doc coverage <")}
    out += ["", "### Pre-specified sensitivity thresholds (I3 retention, I4 coverage)", "",
            "Flag counts at each threshold; REF rows are false alarms, mutant rows are "
            "detections over all runs.", "",
            "| check | variant | rule | lower threshold | primary | upper threshold |",
            "|---|---|---|---|---|---|"]
    for key, x in R.get("sensitivity_summary", {}).items():
        c, v = key.split("|")
        lo_t, p_t, hi_t, rule = thr[c]
        cell = [f"{x[s]['k']}/{x[s]['n']} = {f(x[s]['rate_ci'][0], 2)} "
                f"[{f(x[s]['rate_ci'][1], 2)}, {f(x[s]['rate_ci'][2], 2)}]"
                for s in ("lo", "primary", "hi")]
        out.append(f"| {c} | {v} | {rule} {lo_t} / {p_t} / {hi_t} | " + " | ".join(cell) + " |")
    out += ["", "I4 per run (document coverage and flags at 20% / 30% / 40%):", "",
            "| corpus/lexicon | variant | coverage | <20% | <30% | <40% | output changed |",
            "|---|---|---|---|---|---|---|"]
    for s4 in sorted((x for x in R.get("sensitivity_runs", []) if x["check"] == "I4"),
                     key=lambda x: (x["cfg"].get("corpus"), x["cfg"].get("lexicon"),
                                    x["variant"])):
        out.append(f"| {s4['cfg'].get('corpus')}/{s4['cfg'].get('lexicon')} | {s4['variant']} | "
                   f"{f(s4['value'])} | {f(s4['flag_lo'])} | {f(s4['flag'])} | "
                   f"{f(s4['flag_hi'])} | {f(s4['changed_vs_ref'])} |")
    out += ["", "### Invariant checks: false alarms on reference (correct) runs", "",
            "| scope | false alarms | rate [95% CI] |", "|---|---|---|"]
    for k, x in list(R["false_alarm"].items()) + [(f"check {c}", x) for c, x in
                                                   R["false_alarm_by_check"].items()]:
        p, lo, hi = x["rate_ci"]
        out.append(f"| {k} | {x['k']}/{x['n']} | {f(p, 2)} [{f(lo, 2)}, {f(hi, 2)}] |")
    if "lint" in R:
        out += ["", "### Linters (default pylint; ruff default; ruff --select ALL)", "",
                "hit = any message on a mutated line; new = (line, code) absent from the "
                "reference; semantic = excluding layout codes (line length etc.).", "",
                "| mutant | pylint msgs ref->mut, hit/new/semantic | ruff default | "
                "ruff ALL |", "|---|---|---|---|"]
        for mid, t in R["lint"].items():
            cells = []
            for tool in ("pylint", "ruff_default", "ruff_all"):
                x = t[tool]
                cells.append(f"{x['n_messages_ref']}->{x['n_messages']}, "
                             f"{f(x['hit'])}/{f(x['new_hit'])}/{f(x['semantic_new_hit'])}")
            out.append(f"| {mid} | " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"
