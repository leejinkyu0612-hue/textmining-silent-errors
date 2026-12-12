"""Review R1 (post-hoc, exploratory) item 6: semantic-preserving mutant variants.

Two extra variants each for F1 (LDA), F2 and F5: different code, same fault. They are written to
code/mutants_sp/, run on 20NG (seed 1, k = 10 for LDA; m = 100 for F2; n = 5,000), and the
invariant checks run inside the scripts exactly as in the main grid.
-> results/r1/sp_runs/*.json, results/r1/sp_variants.json
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent
SP = CODE / "mutants_sp"
OUT = CODE.parent / "results" / "r1"
RUNS = OUT / "sp_runs"
MAIN = CODE.parent / "results" / "main" / "runs"

VARIANTS = {
    "F1_v1_modulo": ("lda_topics.py", "topic words looked up at (id + 1) mod k", [
        ('        "keywords": topic_words[tid],', '        "keywords": topic_words[(tid + 1) % args.k],')]),
    "F1_v2_sorted_position": ("lda_topics.py",
                              "rows sorted by topic size, keywords taken by row position", [
        ("for tid in range(args.k):",
         "for pos, tid in enumerate(sorted(range(args.k), key=lambda t: -int((dominant == t).sum()))):"),
        ('        "keywords": topic_words[tid],', '        "keywords": topic_words[pos],')]),
    "F2_v1_invocab_loop": ("term_share.py", "denominator = in-vocabulary tokens counted per document", [
        ("denominator = sum(len(t) for t in texts)",
         "denominator = sum(sum(1 for w in t if w in vectorizer.vocabulary_) for t in texts)")]),
    "F2_v2_l1_normalize": ("term_share.py",
                           "shares from l1-normalised truncated counts (no explicit denominator)", [
        ("denominator = sum(len(t) for t in texts)\nshares = counts / denominator",
         "from sklearn.preprocessing import normalize\n"
         "shares = normalize(counts.reshape(1, -1).astype(float), norm=\"l1\").ravel()"),
        ('reported = {"table": table, "denominator": float(denominator)}',
         '# no denominator variable in this code: the reported one is implied by the table\n'
         'denominator = table[0]["count"] / table[0]["share"]\n'
         'reported = {"table": table, "denominator": float(denominator)}')]),
    "F5_v1_split": ("term_count.py", "substring count via str.split", [
        ("    term_counts[term] = sum(doc.count(term) for doc in token_docs)",
         "    term_counts[term] = sum(len(doc.split(term)) - 1 for doc in raw_docs)")]),
    "F5_v2_joined_text": ("term_count.py", "substring count on the whole corpus joined into one string", [
        ("term_counts = {}", 'joined = " ".join(raw_docs)\nterm_counts = {}'),
        ("    term_counts[term] = sum(doc.count(term) for doc in token_docs)",
         "    term_counts[term] = joined.count(term)")]),
}
CFG = {"lda_topics.py": ["--corpus=20ng", "--k=10", "--seed=1"],
       "term_share.py": ["--corpus=20ng", "--m=100"], "term_count.py": ["--corpus=20ng"]}
TAG = {"lda_topics.py": "corpus20ng_k10_seed1", "term_share.py": "corpus20ng_m100",
       "term_count.py": "corpus20ng"}
ORIG = {"F1": "F1g", "F2": "F2", "F5": "F5"}


def main():
    SP.mkdir(exist_ok=True)
    RUNS.mkdir(parents=True, exist_ok=True)
    res = {}
    for vid, (script, desc, edits) in VARIANTS.items():
        src = (CODE / "ref" / script).read_text(encoding="utf-8")
        for old, new in edits:
            assert src.count(old) == 1, (vid, old)
            src = src.replace(old, new)
        path = SP / f"m_{vid.lower()}.py"
        path.write_text(src, encoding="utf-8")
        out = RUNS / f"{vid}.json"
        cmd = [sys.executable, str(path), *CFG[script], "--n=5000", f"--out={out}"]
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", cwd=str(CODE),
                           env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
        if p.returncode:
            res[vid] = {"returncode": p.returncode, "stderr": p.stderr[-1500:]}
            print(vid, "FAILED", p.stderr[-800:])
            continue
        d = json.loads(out.read_text(encoding="utf-8"))
        sname = script[:-3]
        ref = json.loads((MAIN / sname / f"REF__{TAG[script]}.json").read_text(encoding="utf-8"))
        orig = json.loads((MAIN / sname / f"{ORIG[vid[:2]]}__{TAG[script]}.json")
                          .read_text(encoding="utf-8"))
        same = lambda a, b: json.dumps(a["reported"], sort_keys=True) == json.dumps(  # noqa: E731
            b["reported"], sort_keys=True)
        e = {"fault": vid[:2], "script": script, "description": desc,
             "returncode": p.returncode, "config": " ".join(CFG[script]) + " --n=5000",
             "output_changed_vs_ref": not same(d, ref),
             "output_identical_to_original_mutant": same(d, orig),
             "checks": {c: {"flag": v["flag"], "value": v["value"]} for c, v in d["checks"].items()},
             "any_check_flag": any(v["flag"] for v in d["checks"].values())}
        if vid.startswith("F2"):
            e["reported_top_share"] = d["reported"]["table"][0]["share"]
            e["ref_top_share"] = ref["reported"]["table"][0]["share"]
            e["inflation_top_term"] = e["reported_top_share"] / e["ref_top_share"]
        if vid.startswith("F5"):
            rc, mc = dict(ref["reported"]["table"]), dict(d["reported"]["table"])
            e["aggregate_ratio"] = sum(mc.values()) / sum(rc.values())
        if vid.startswith("F1"):
            mk = {int(k): v for k, v in d["diagnostics"]["model_keywords"].items()}
            e["rows_with_wrong_keywords"] = sum(r["keywords"] != mk[r["topic"]]
                                                for r in d["reported"]["rows"])
        res[vid] = e
        print(vid, {k: e[k] for k in ("output_changed_vs_ref", "output_identical_to_original_mutant",
                                     "any_check_flag")}, e["checks"], flush=True)
    (OUT / "sp_variants.json").write_text(json.dumps(res, indent=1, ensure_ascii=False),
                                          encoding="utf-8")


if __name__ == "__main__":
    main()
