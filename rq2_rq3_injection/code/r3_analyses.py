"""Review R3 (post-hoc): fault-class split of detection, output_changed definition checks,
F7 rank-change mechanism, F6 zero p-values. -> results/r3/r3.json"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import common  # noqa: E402

RES = common.RESULTS
OUT = RES / "r3"
OUT.mkdir(exist_ok=True)
RUNS = RES / "main" / "runs"
MAN = list(csv.DictReader(open(RES / "experiment_manifest.csv", encoding="utf-8")))


def load(rid):
    s, stem = rid.split("/")
    return json.loads((RUNS / s / f"{stem}.json").read_text(encoding="utf-8"))


IMPL = {"F1g", "F1b", "F2", "F4b", "F5", "F6", "F7", "F8"}
INTENT = {"F3_005", "F3_010", "F3_020", "F4a", "F9"}


def split():
    out = {}
    groups = {"implementation (F1, F2, F4b, F5, F6, F7, F8)": IMPL,
              "intent-dependent (F3, F4a, F9)": INTENT, "combined F4ab": {"F4ab"},
              "reviewer: F1, F2, F5-F8": {"F1g", "F1b", "F2", "F5", "F6", "F7", "F8"},
              "reviewer: F3 and F9": {"F3_005", "F3_010", "F3_020", "F9"},
              "reviewer: F4 (F4a, F4b, F4ab)": {"F4a", "F4b", "F4ab"}}
    for name, ids in groups.items():
        rs = [r for r in MAN if r["mutant_id"] in ids]
        ch = [r for r in rs if r["output_changed"] == "True"]
        det = lambda x: sum(r["invariant_detected_primary"] == "True" for r in x)  # noqa: E731
        out[name] = {"runs": len(rs), "output_changed": len(ch), "detected_all": det(rs),
                     "detected_changed": det(ch),
                     "by_mutant": {m: {"runs": sum(r["mutant_id"] == m for r in rs),
                                       "changed": sum(r["mutant_id"] == m for r in ch),
                                       "detected": det([r for r in rs if r["mutant_id"] == m])}
                                   for m in sorted(ids)}}
    return out


def changed_detail():
    """Which reported fields differ between each mutant and its reference."""
    res = defaultdict(Counter)
    f8 = []
    for r in MAN:
        if r["fault_id"] == "REF":
            continue
        a, b = load(r["run_id"])["reported"], load(r["reference_id"])["reported"]
        diff = sorted(k for k in set(a) | set(b) if json.dumps(a.get(k), sort_keys=True)
                      != json.dumps(b.get(k), sort_keys=True))
        res[r["mutant_id"]]["+".join(diff) or "(none)"] += 1
        if r["mutant_id"] == "F8":
            m, ref = load(r["run_id"]), load(r["reference_id"])
            f8.append({"run": r["run_id"], "fields_differing": diff,
                       "terms_identical": a["terms"] == b["terms"],
                       "pixel_sd_mut": m["checks"]["I8"]["value"],
                       "pixel_sd_ref": ref["checks"]["I8"]["value"]})
    return {k: dict(v) for k, v in res.items()}, f8


def f7():
    per_cfg = defaultdict(list)
    tot = Counter()
    for r in MAN:
        if r["mutant_id"] != "F7":
            continue
        m, ref = load(r["run_id"]), load(r["reference_id"])
        raw = ref["diagnostics"]["raw_weights"]
        for t, lst in m["reported"]["weights"].items():
            rw = dict((w, p) for w, p in raw[t])
            mw = dict((w, p) for w, p in lst)
            for w in mw:  # parsed weight = raw weight formatted with %.3f
                tot["words"] += 1
                tot["parsed_equals_3dp_of_raw"] += abs(mw[w] - float("%.3f" % rw[w])) < 1e-12
            cnt = Counter(mw.values())
            ra, rb = ref["reported"]["ranking"][t], m["reported"]["ranking"][t]
            for pos, (x, y) in enumerate(zip(ra, rb)):
                tot["positions"] += 1
                if x != y:
                    tot["changed"] += 1
                    tot["changed_word_in_tie_group"] += cnt[mw[y]] > 1
                    tot["changed_word_alphabetic_within_tie"] += True
            # within each tie group the mutant order is alphabetical
            for val, c in cnt.items():
                if c > 1:
                    grp = [w for w in rb if mw[w] == val]
                    tot["tie_groups"] += 1
                    tot["tie_groups_alphabetical"] += grp == sorted(grp)
            tot["ref_ranking_equals_show_topic_order"] += ra == [w for w, _ in raw[t]]
            tot["topics"] += 1
            tot["words_set_identical"] += set(ra) == set(rb)
        per_cfg[(r["corpus"], r["parameter"])].append(
            sum(x != y for t in m["reported"]["ranking"]
                for x, y in zip(ref["reported"]["ranking"][t], m["reported"]["ranking"][t]))
            / sum(len(v) for v in ref["reported"]["ranking"].values()))
    med = {f"{c} {p}": sorted(v)[len(v) // 2] for (c, p), v in per_cfg.items()}
    return dict(tot), med


def f6():
    res = {}
    for c in ("20ng", "imdb", "nsmc"):
        e = Counter()
        for r in MAN:
            if r["mutant_id"] != "F6" or r["corpus"] != c:
                continue
            m, ref = load(r["run_id"]), load(r["reference_id"])
            B = m["config"]["n_perm"]
            ex = m["diagnostics"]["exceed"]
            e["runs"] += 1
            e["pvalues"] += len(ex)
            e["zero_p"] += sum(p == 0 for p in m["reported"]["pvalues"])
            e["mut_equals_b_over_B"] += all(abs(p - b / B) < 1e-15 for p, b in
                                            zip(m["reported"]["pvalues"], ex))
            e["ref_equals_b1_over_B1"] += all(abs(p - (b + 1) / (B + 1)) < 1e-15 for p, b in
                                              zip(ref["reported"]["pvalues"], ref["diagnostics"]["exceed"]))
            e["ref_zero_p"] += sum(p == 0 for p in ref["reported"]["pvalues"])
            e[f"zero_p_nperm{B}"] += sum(p == 0 for p in m["reported"]["pvalues"])
            e[f"pvalues_nperm{B}"] += len(ex)
            e["runs_with_any_zero"] += any(p == 0 for p in m["reported"]["pvalues"])
        res[c] = dict(e)
    return res


def main():
    s = split()
    ch, f8 = changed_detail()
    t7, m7 = f7()
    p6 = f6()
    out = {"split": s, "changed_fields": ch, "f8_changed": f8, "f7": t7, "f7_rank_change_median": m7,
           "f6": p6}
    (OUT / "r3.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=0, ensure_ascii=False))


if __name__ == "__main__":
    main()
