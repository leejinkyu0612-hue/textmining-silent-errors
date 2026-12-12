"""Collect every number the Methods/Results sections need -> results/method_notes.md"""
from __future__ import annotations

import json
import re
import statistics as st
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import checks  # noqa: E402
import common  # noqa: E402
from run_grid import GRIDS, build_chains  # noqa: E402

RES = CODE.parent / "results"


def f(x, d=3):
    if x is None:
        return "NA"
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, int):
        return f"{x:,}"
    return f"{x:.{d}f}"


def main():
    s = json.loads((RES / "summary.json").read_text(encoding="utf-8"))
    meta = json.loads((common.SAMPLES / "meta_n5000.json").read_text(encoding="utf-8"))
    from analyze import read_jsonl

    jobs = read_jsonl(RES / "main" / "jobs.jsonl")
    n_out = len(list((RES / "main" / "runs").glob("*/*.json")))
    L = []
    L += ["# Method notes: fault-injection experiment (RQ2/RQ3), main run", "",
          f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')} KST from results/summary.json, "
          "results/main/jobs.jsonl, data/samples, results/env.txt, results/lint.json.", ""]

    # ---- data
    L += ["## Data and samples", "",
          "| corpus | language | population after dropping empty docs | sample n | gold labels in "
          "sample | mean topic tokens/doc | mean all tokens/doc |", "|---|---|---|---|---|---|---|"]
    for c in ("20ng", "nsmc", "imdb"):
        docs = common.load_sample(c, 5000)
        lab = Counter(str(d["label"]) for d in docs)
        labs = (f"{len(lab)} categories (min {min(lab.values())}, max {max(lab.values())})"
                if c == "20ng" else ", ".join(f"{k}: {v}" for k, v in sorted(lab.items())))
        L.append(f"| {c} | {common.CORPUS_LANG[c]} | {f(meta[c]['population'])} | "
                 f"{f(meta[c]['n'])} | {labs} | "
                 f"{st.mean(len(d['toks_topic']) for d in docs):.1f} | "
                 f"{st.mean(len(d['morphs']) for d in docs):.1f} |")
    L += ["", "Sampling: seed 2026, stratified by gold label (20NG: 20 newsgroups; NSMC/IMDB: "
          "pos/neg), sklearn train_test_split. Raw populations before dropping empty docs: "
          "20NG 18,846 (subset='all', headers/footers/quotes removed); NSMC ratings_test 50,000; "
          "IMDB test 25,000.", ""]

    # ---- grid
    chains = build_chains("main")
    per_script = Counter(j["script"] for c in chains for j in c)
    per_variant = Counter((j["script"], j["variant"]) for c in chains for j in c)
    g = GRIDS["main"]
    L += ["## Grid", "", f"Grid parameters: `{g}`.", "",
          f"Total runs: {sum(per_script.values())} ({len(chains)} chains); reference runs "
          f"{sum(v for (sc, va), v in per_variant.items() if va == 'REF')}, mutant runs "
          f"{sum(v for (sc, va), v in per_variant.items() if va != 'REF')}.", "",
          "| script | runs | variants (runs each) |", "|---|---|---|"]
    for sc, n in sorted(per_script.items()):
        vs = ", ".join(f"{va} {k}" for (s2, va), k in sorted(per_variant.items()) if s2 == sc)
        L.append(f"| {sc} | {n} | {vs} |")

    # ---- runtimes
    fin = [datetime.fromisoformat(j["finished"]) for j in jobs]
    starts = [t - timedelta(seconds=j["seconds"]) for t, j in zip(fin, jobs)]
    wall = (max(fin) - min(starts)).total_seconds()
    by = defaultdict(list)
    for j in jobs:
        by[(j["script"], j["cfg"].get("corpus"))].append(j["seconds"])
    L += ["", "## Runtime (CPU only, 12 parallel workers, 1 BLAS/torch thread per job)", "",
          f"Grid wall time {wall / 60:.1f} min ({min(starts):%H:%M:%S} to {max(fin):%H:%M:%S}, "
          f"2026-12-12 KST); summed job time {sum(j['seconds'] for j in jobs) / 60:.1f} min; "
          f"jobs logged {len(jobs)}; non-zero exit codes "
          f"{sum(1 for j in jobs if j['returncode'] != 0)}. Run outputs present: {n_out}. "
          f"{n_out - len(jobs)} job-log records were lost to a concurrent-append race in the "
          "runner's log writer (fixed afterwards with a lock); their output files exist and are "
          "written only at the successful end of a script, so they completed; their runtimes "
          "are not in the per-job statistics.", "",
          "| script | corpus | jobs | median s/job | max s/job |", "|---|---|---|---|---|"]
    for (sc, c), v in sorted(by.items()):
        L.append(f"| {sc} | {c} | {len(v)} | {st.median(v):.1f} | {max(v):.1f} |")
    runlog = (RES / "main_runlog.txt").read_bytes().replace(b"\x00", b"").decode("utf-8", "replace")
    m = re.findall(r"(START|END) (\d{4}-\d\d-\d\dT[\d:]+)", runlog)
    if m:
        L += ["", "Launcher START/END (covers prep check, mutants, lint, grid; the launcher's own analysis step stopped on the interleaved job log and analysis was re-run manually after the reader fix, about 29 s): " +
              "; ".join(f"{a} {b}" for a, b in m) + "."]
    pre = (RES / "prep_n5000.log").read_bytes().replace(b"\x00", b"").decode("utf-8", "replace")
    L += ["", "Sample preparation at n = 5,000 (tokenization incl. Kiwi / NLTK tagger, "
          "embeddings): " + "; ".join(re.findall(r"(\w+: n=5000 [\d.]+s)", pre)) + "."]

    # ---- versions
    env = (RES / "env.txt").read_text(encoding="utf-8").splitlines()
    head = [x for x in env[:6] if x and not x.startswith("#")]
    keyp = env[env.index("# key packages") + 1:env.index("# pip freeze (pinned)") - 1]
    L += ["", "## Software and hardware", ""] + [f"- {x}" for x in head] + \
         ["- packages: " + ", ".join(keyp)]

    # ---- model settings + checks
    L += ["", "## Fixed settings", "",
          "- LDA: gensim LdaModel(passes=10, iterations=100, chunksize=2000, alpha='symmetric', "
          "random_state=seed); dictionary filter_extremes(no_below=5, no_above=0.5) in the "
          "reference; topic table top 10 words; documents assigned to argmax topic.",
          "- BERTopic: UMAP(n_neighbors=15, n_components=5, min_dist=0.0, metric='cosine', "
          "random_state=seed), HDBSCAN(min_cluster_size=10, eom), CountVectorizer on topic "
          "tokens, top_n_words=10, language 'english' (20NG) / 'multilingual' (NSMC); embeddings "
          "all-MiniLM-L6-v2 (English), paraphrase-multilingual-MiniLM-L12-v2 (Korean).",
          "- NPMI: gensim CoherenceModel(coherence='c_npmi') on the sample's topic tokens with an "
          "unfiltered dictionary.",
          "- Permutation test: 20 most document-frequent terms, two-sided difference in mean "
          "per-document relative frequency; groups pos/neg (NSMC, IMDB), comp.* vs rest (20NG).",
          "- Bootstrap: 1,000 document resamples, seed 2026, models held fixed; percentile CIs. "
          "F1 share error: point estimate with seed IQR, no bootstrap CI.",
          f"- Check thresholds: I3 > {checks.I3_THRESHOLDS[0]:.0%} (sensitivity "
          f"{checks.I3_THRESHOLDS[1]:.0%}/{checks.I3_THRESHOLDS[2]:.0%}); I4 < "
          f"{checks.I4_THRESHOLDS[0]:.0%} (sensitivity {checks.I4_THRESHOLDS[1]:.0%}/"
          f"{checks.I4_THRESHOLDS[2]:.0%}); I5 > {checks.I5_THRESHOLD}; I8 pixel std < "
          f"{checks.I8_MIN_STD}; I9 Hangul share > 50%."]

    # ---- descriptive reference numbers
    runs = RES / "main" / "runs"
    voc, bt = defaultdict(list), defaultdict(list)
    for p in (runs / "lda_topics").glob("REF__*.json"):
        d = json.loads(p.read_text(encoding="utf-8"))
        voc[(d["config"]["corpus"], d["config"]["k"])].append(
            (d["reported"]["vocab_size"], d["diagnostics"]["npmi"]))
    for p in (runs / "bertopic_topics").glob("*.json"):
        d = json.loads(p.read_text(encoding="utf-8"))
        bt[(d["config"]["corpus"], p.name.split("__")[0])].append(
            (d["reported"]["n_topics"], d["reported"]["outlier_share"]))
    L += ["", "## Reference pipeline descriptives", "",
          "| corpus | k | LDA vocabulary (no_below=5, no_above=0.5) | NPMI median over seeds |",
          "|---|---|---|---|"]
    for (c, k), v in sorted(voc.items()):
        L.append(f"| {c} | {k} | {f(v[0][0])} | {st.median(x[1] for x in v):.3f} |")
    L += ["", "| corpus | BERTopic variant | topics per seed | outlier share per seed |",
          "|---|---|---|---|"]
    for (c, va), v in sorted(bt.items()):
        L.append(f"| {c} | {va} | {', '.join(str(x[0]) for x in v)} | "
                 f"{', '.join(f'{x[1]:.3f}' for x in v)} |")

    # ---- RQ3 headline
    R = s["rq3"]
    fa = R["false_alarm"]["all_reference_runs"]
    L += ["", "## RQ3 headline numbers", "",
          f"- Completion: {R['completion']}.",
          f"- False alarms on reference runs: {fa['k']}/{fa['n']} "
          f"({fa['rate_ci'][0]:.3f}, 95% CI {fa['rate_ci'][1]:.3f}-{fa['rate_ci'][2]:.3f}).",
          "", "| mutant | detected / all runs (rate, 95% CI) | detected / output-changed runs "
          "(rate, 95% CI) |", "|---|---|---|"]
    for v, d in R["detection"].items():
        def w(x):
            if not x:
                return "NA"
            return f"{x['k']}/{x['n']} ({x['rate_ci'][0]:.2f}, {x['rate_ci'][1]:.2f}-{x['rate_ci'][2]:.2f})"
        L.append(f"| {v} | {w(d.get('any'))} | {w(d.get('any_changed_only'))} |")
    lint = json.loads((RES / "lint.json").read_text(encoding="utf-8"))
    L += ["", "Linter message totals on reference scripts (pylint / ruff default / ruff ALL): " +
          "; ".join(f"{sc} {v['pylint']['n_messages']}/{v['ruff_default']['n_messages']}/"
                    f"{v['ruff_all']['n_messages']}" for sc, v in lint["reference"].items()) + ".",
          "Mutants with any message on a mutated line: " +
          (", ".join(f"{m} ({', '.join(t for t, x in e['tools'].items() if x['hit'])})"
                     for m, e in lint["mutants"].items()
                     if any(x["hit"] for x in e["tools"].values())) or "none") +
          ". Mutants with a new non-layout message on a mutated line: " +
          (", ".join(m for m, e in lint["mutants"].items() if e["any_tool_semantic_new_hit"])
           or "none") + "."]

    ex = RES / "exploratory_bertopic_language.json"
    if ex.exists():
        e = json.loads(ex.read_text(encoding="utf-8"))
        L += ["", "## Exploratory: BERTopic default language='english' on NSMC (not pre-registered)",
              "", "| seed | variant | topics | topics with all 10 keywords empty | empty keyword "
              "slots | distinct non-empty keywords | same doc-topic assignment as reference |",
              "|---|---|---|---|---|---|---|"]
        for r in e["runs"]:
            for lab, key in (("default 'english'", "default_english"),
                             ("reference 'multilingual'", "reference_multilingual")):
                x = r.get(key)
                if x:
                    L.append(f"| {r['seed']} | {lab} | {x['n_topics']} | "
                             f"{x['topics_all_keywords_empty']} | {x['empty_keyword_slots']}/"
                             f"{x['keyword_slots']} | {x['distinct_nonempty_keywords']} | "
                             f"{f(r.get('same_topic_assignment')) if key == 'default_english' else '-'} |")
    (RES / "method_notes.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote method_notes.md", len(L), "lines")


if __name__ == "__main__":
    main()
