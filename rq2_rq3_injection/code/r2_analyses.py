"""Review R2 (post-hoc) items 1, 2 and 5: macro detection rates, F1 row-mapping check, and
manifest / configuration checks. -> results/r2/{macro_detection.json, f1_mapping.csv,
f1_mapping.json, manifest_checks.json}"""
from __future__ import annotations

import csv
import difflib
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import common  # noqa: E402

RES = common.RESULTS
OUT = RES / "r2"
OUT.mkdir(exist_ok=True)
RUNS = RES / "main" / "runs"
MAN = list(csv.DictReader(open(RES / "experiment_manifest.csv", encoding="utf-8")))


def load(run_id):
    s, stem = run_id.split("/")
    return json.loads((RUNS / s / f"{stem}.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ 1 macro detection
def macro():
    muts = [r for r in MAN if r["fault_id"] != "REF"]
    out = {}
    for unit in ("fault_id", "mutant_id"):
        groups = sorted({r[unit] for r in muts})
        for lab in ("primary", "sensitive"):
            for sub in ("all", "changed"):
                rates = {}
                for g in groups:
                    rs = [r for r in muts if r[unit] == g and (sub == "all"
                                                                or r["output_changed"] == "True")]
                    if rs:
                        rates[g] = sum(r[f"invariant_detected_{lab}"] == "True" for r in rs) / len(rs)
                out[f"{unit}|{lab}|{sub}"] = {"n_units": len(rates),
                                              "macro": sum(rates.values()) / len(rates),
                                              "per_unit": rates}
        for lab in ("primary", "sensitive"):
            for sub in ("all", "changed"):
                rs = [r for r in muts if sub == "all" or r["output_changed"] == "True"]
                out[f"micro|{lab}|{sub}"] = {"k": sum(r[f"invariant_detected_{lab}"] == "True"
                                                      for r in rs), "n": len(rs)}
    return out


# ------------------------------------------------------------------ 2 F1 mapping
def f1_mapping():
    rows_out, summ = [], defaultdict(Counter)
    for r in MAN:
        if r["fault_id"] != "F1":
            continue
        mut, ref = load(r["run_id"]), load(r["reference_id"])
        mk = {int(k): v for k, v in mut["diagnostics"]["model_keywords"].items()}
        rk = {int(k): v for k, v in ref["diagnostics"]["model_keywords"].items()}
        same_model = mk == rk
        same_assign = (mut["diagnostics"].get("assigned") or mut["diagnostics"].get("dominant")) == \
                      (ref["diagnostics"].get("assigned") or ref["diagnostics"].get("dominant"))
        by_kw = {tuple(v): t for t, v in mk.items() if v}
        ref_rows = {x["topic"]: x for x in ref["reported"]["rows"]}
        topics = sorted(t for t in mk)
        for x in mut["reported"]["rows"]:
            t = x["topic"]
            src = by_kw.get(tuple(x["keywords"])) if x["keywords"] else None
            rr = ref_rows[t]
            e = {"run_id": r["run_id"], "mutant": r["mutant_id"], "corpus": r["corpus"],
                 "row_topic_id": t, "displayed_keywords_empty": not x["keywords"],
                 "keywords_equal_reference_row": x["keywords"] == rr["keywords"],
                 "true_topic_of_displayed_keywords": "" if src is None else src,
                 "offset_true_minus_row": "" if src is None else src - t,
                 "n_docs_equal_reference_row": x["n_docs"] == rr["n_docs"],
                 "is_outlier_row": t == -1, "is_last_topic": t == max(topics),
                 "model_identical_to_reference": same_model,
                 "assignments_identical_to_reference": same_assign}
            rows_out.append(e)
            key = r["mutant_id"]
            summ[key]["rows"] += 1
            summ[key]["keywords_equal_reference_row"] += e["keywords_equal_reference_row"]
            summ[key]["n_docs_equal_reference_row"] += e["n_docs_equal_reference_row"]
            summ[key][f"offset={e['offset_true_minus_row']}" if src is not None
                      else "keywords_empty"] += 1
            if t == -1:
                summ[key][f"outlier_row_shows_topic={src}"] += 1
            if t == max(topics):
                summ[key][f"last_topic_row_{'empty' if src is None else 'topic=' + str(src)}"] += 1
        summ[r["mutant_id"]]["runs"] += 1
        summ[r["mutant_id"]]["runs_model_identical"] += same_model
        summ[r["mutant_id"]]["runs_assign_identical"] += same_assign
    with open(OUT / "f1_mapping.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows_out[0]))
        w.writeheader()
        w.writerows(rows_out)
    return {k: dict(v) for k, v in summ.items()}


# ------------------------------------------------------------------ 5 manifest checks
def sample_hashes():
    out = {}
    for c in ("20ng", "nsmc", "imdb"):
        docs = common.load_sample(c, 5000)
        ids = [str(d["id"]) for d in docs]
        out[c] = {"n": len(ids), "unique_ids": len(set(ids)),
                  "sha256_doc_ids": hashlib.sha256("\n".join(ids).encode()).hexdigest()[:16],
                  "sha256_file": hashlib.sha256((common.SAMPLES / f"{c}_n5000.jsonl")
                                                .read_bytes()).hexdigest()[:16]}
    return out


def config_checks():
    res = {"runs_checked": 0, "config_n_values": Counter(), "config_mismatch": [],
           "gold_mismatch": [], "gold_compared": 0}
    for r in MAN:
        if r["fault_id"] == "REF":
            d = load(r["run_id"])
            res["config_n_values"][d["config"]["n"]] += 1
            continue
        mut, ref = load(r["run_id"]), load(r["reference_id"])
        res["runs_checked"] += 1
        res["config_n_values"][mut["config"]["n"]] += 1
        a = {k: v for k, v in mut["config"].items() if k != "out"}
        b = {k: v for k, v in ref["config"].items() if k != "out"}
        if a != b:
            res["config_mismatch"].append(r["run_id"])
        if "gold" in mut["diagnostics"]:
            res["gold_compared"] += 1
            if mut["diagnostics"]["gold"] != ref["diagnostics"]["gold"]:
                res["gold_mismatch"].append(r["run_id"])
    res["config_n_values"] = dict(res["config_n_values"])
    return res


def script_diffs():
    manifest = json.loads((CODE / "mutants" / "manifest.json").read_text(encoding="utf-8"))
    out = {}
    for mid, m in manifest.items():
        a = (CODE / "ref" / m["script"]).read_text(encoding="utf-8").splitlines()
        b = (CODE / "mutants" / f"m_{mid.lower()}.py").read_text(encoding="utf-8").splitlines()
        changed = []
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
            if tag != "equal":
                changed.append({"op": tag, "ref_lines": list(range(i1 + 1, i2 + 1)),
                                "mut_lines": list(range(j1 + 1, j2 + 1)),
                                "ref": a[i1:i2], "mut": b[j1:j2]})
        mut_lines = sorted({ln for c in changed for ln in c["mut_lines"]})
        out[mid] = {"script": m["script"], "manifest_lines": m["lines"],
                    "changed_mut_lines": mut_lines,
                    "only_manifest_lines_changed": set(mut_lines) <= set(m["lines"]) and
                    len(a) == len(b), "diff": changed}
    return out


def perm_same():
    res = {"pairs": 0, "exceed_identical": 0, "observed_identical": 0, "terms_identical": 0}
    for r in MAN:
        if r["mutant_id"] != "F6":
            continue
        mut, ref = load(r["run_id"]), load(r["reference_id"])
        res["pairs"] += 1
        res["exceed_identical"] += mut["diagnostics"]["exceed"] == ref["diagnostics"]["exceed"]
        res["observed_identical"] += mut["reported"]["observed"] == ref["reported"]["observed"]
        res["terms_identical"] += mut["reported"]["terms"] == ref["reported"]["terms"]
    return res


def model_identity():
    """LDA / BERTopic: does each mutant run reuse the reference model (same keywords)?"""
    res = defaultdict(Counter)
    for r in MAN:
        if r["script"] not in ("lda_topics", "bertopic_topics") or r["fault_id"] == "REF":
            continue
        mut, ref = load(r["run_id"]), load(r["reference_id"])
        same = mut["diagnostics"]["model_keywords"] == ref["diagnostics"]["model_keywords"]
        k = r["mutant_id"] + ("|" + r["corpus"] if r["mutant_id"] == "F9" else "")
        res[k]["runs"] += 1
        res[k]["model_keywords_identical"] += same
    return {k: dict(v) for k, v in res.items()}


def group_balance():
    out = {}
    for c in ("20ng", "nsmc", "imdb"):
        g = common.binary_labels(c, common.load_sample(c, 5000))
        out[c] = {"group1": int(g.sum()), "group0": int((1 - g).sum())}
    return out


def main():
    m = macro()
    (OUT / "macro_detection.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    for k, v in m.items():
        print(k, {kk: vv for kk, vv in v.items() if kk != "per_unit"})
    f1 = f1_mapping()
    (OUT / "f1_mapping.json").write_text(json.dumps(f1, indent=1), encoding="utf-8")
    for k, v in f1.items():
        print(k, v)
    mc = {"sample_hashes": sample_hashes(), "config": config_checks(),
          "script_diffs": script_diffs(), "f6_same_permutations": perm_same(),
          "model_identity": model_identity(), "perm_groups": group_balance()}
    (OUT / "manifest_checks.json").write_text(json.dumps(mc, indent=1, ensure_ascii=False,
                                                         default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in mc.items() if k != "script_diffs"}, indent=0,
                     default=str))
    for mid, d in mc["script_diffs"].items():
        print(mid, d["manifest_lines"], d["changed_mut_lines"], d["only_manifest_lines_changed"])


if __name__ == "__main__":
    main()
