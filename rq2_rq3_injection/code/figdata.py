"""Publication figure data (CSV) from the main-run outputs -> results/figdata/*.csv"""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
from analyze import wilson  # noqa: E402

RES = CODE.parent / "results"
OUT = RES / "figdata"


def write(name, rows):
    OUT.mkdir(exist_ok=True)
    with open(OUT / name, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(name, len(rows))


def main():
    s = json.loads((RES / "summary.json").read_text(encoding="utf-8"))
    E = s["rq2_effects"]

    # F2 inflation vs m
    rows = []
    for e in sorted(E["F2"], key=lambda e: (e["cfg"]["corpus"], e["cfg"]["m"])):
        d = e["detail"]
        rows.append({"corpus": e["cfg"]["corpus"], "m": e["cfg"]["m"],
                     "inflation_ratio": d["inflation_median"],
                     "ci_low": d["inflation_ci"][0], "ci_high": d["inflation_ci"][1],
                     "in_vocab_token_share": d["vocab_token_coverage"]})
    write("fig_f2_inflation_vs_m.csv", rows)

    # F3 removed share vs no_above
    floor = {(e["cfg"]["corpus"], e["cfg"]["k"]): e["jaccard_ref_vs_ref_other_seed"]
             for e in E.get("F3_seed_baseline", [])}
    rows = []
    for v, na in (("F3_005", 0.05), ("F3_010", 0.1), ("F3_020", 0.2)):
        for e in E[v]:
            c, k = e["cfg"]["corpus"], e["cfg"]["k"]
            fl = floor.get((c, k), {})
            rows.append({"corpus": c, "k": k, "no_above": na, "n_seeds": e["n_seeds"],
                         "removed_share_median": e["ref_top10_removed"]["median"],
                         "removed_share_q1": e["ref_top10_removed"]["q1"],
                         "removed_share_q3": e["ref_top10_removed"]["q3"],
                         "vocab_ref": e["vocab_ref"]["median"], "vocab_mut": e["vocab_mut"]["median"],
                         "npmi_ref_median": e["npmi_ref"]["median"],
                         "npmi_mut_median": e["npmi_mut"]["median"],
                         "jaccard_median": e["jaccard_matched"]["median"],
                         "jaccard_q1": e["jaccard_matched"]["q1"],
                         "jaccard_q3": e["jaccard_matched"]["q3"],
                         "noise_floor_jaccard_median_exploratory": fl.get("median")})
    rows.sort(key=lambda r: (r["corpus"], r["k"], r["no_above"]))
    write("fig_f3_removed_vs_no_above.csv", rows)

    # F4 accuracy / coverage by condition
    rows = []
    for v in ("F4a", "F4b", "F4ab"):
        for e in E[v]:
            d = e["detail"][0]
            lab = f"{e['cfg']['corpus']}/{e['cfg']['lexicon']}"
            if v == "F4a":
                rows.append({"corpus_lexicon": lab, "condition": "REF", **d["ref"],
                             **{f"diff_{k}": 0.0 for k in d["ref"]},
                             **{f"diff_{k}_ci_low": None for k in d["ref"]},
                             **{f"diff_{k}_ci_high": None for k in d["ref"]}})
            ci = d.get("diff_ci", {})
            rows.append({"corpus_lexicon": lab, "condition": v, **d["mut"],
                         **{f"diff_{k}": d["diff"][k] for k in d["ref"]},
                         **{f"diff_{k}_ci_low": (ci.get(k) or [None, None])[0] for k in d["ref"]},
                         **{f"diff_{k}_ci_high": (ci.get(k) or [None, None])[1] for k in d["ref"]}})
    order = {"REF": 0, "F4a": 1, "F4b": 2, "F4ab": 3}
    rows.sort(key=lambda r: (r["corpus_lexicon"], order[r["condition"]]))
    write("fig_f4_accuracy_coverage.csv", rows)

    # Detection matrix: fault x detector (checks over runs; linters per mutant file)
    per = list(csv.DictReader(open(RES / "per_run.csv", encoding="utf-8")))
    checks = [f"I{i}" for i in range(1, 10)]
    rows = []
    agg = defaultdict(lambda: defaultdict(list))
    for r in per:
        if r["variant"] == "REF":
            continue
        for scope in ("all_runs", "output_changed"):
            if scope == "output_changed" and r["changed_vs_ref"] != "True":
                continue
            for c in checks:
                if r.get(f"{c}_flag") in ("True", "False"):
                    agg[(r["variant"], r["fault"], scope)][c].append(r[f"{c}_flag"] == "True")
            agg[(r["variant"], r["fault"], scope)]["any_check"].append(r["any_check_flag"] == "True")
    for r in per:
        if r["variant"] == "REF":
            for c in checks + ["any_check"]:
                key = f"{c}_flag" if c != "any_check" else "any_check_flag"
                if r.get(key) in ("True", "False"):
                    agg[("REF", "REF (false alarm)", "all_runs")][c].append(r[key] == "True")
    for (variant, fault, scope), d in sorted(agg.items()):
        for det, flags in d.items():
            p, lo, hi = wilson(sum(flags), len(flags))
            rows.append({"mutant": variant, "fault": fault, "detector": det, "type": "invariant",
                         "scope": scope, "k": sum(flags), "n": len(flags), "rate": p,
                         "ci_low": lo, "ci_high": hi})
    lint = json.loads((RES / "lint.json").read_text(encoding="utf-8"))
    for mid, e in lint["mutants"].items():
        for tool, x in e["tools"].items():
            for crit in ("hit", "semantic_new_hit"):
                rows.append({"mutant": mid, "fault": mid[:2], "detector": f"{tool}:{crit}",
                             "type": "linter", "scope": "mutant_file", "k": int(x[crit]), "n": 1,
                             "rate": float(x[crit]), "ci_low": None, "ci_high": None})
    write("fig_detection_matrix.csv", rows)


if __name__ == "__main__":
    main()
