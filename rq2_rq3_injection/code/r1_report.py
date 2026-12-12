"""Review R1: assemble results/revision_R1.md, revision_R1.json and revision_R1.csv from the
files written by r1_analyses.py, r1_lint.py, r1_run_tests.py, r1_sp_variants.py and
r1_rounding.py. Every number is read from those files and rounded once, half-up."""
from __future__ import annotations

import csv
import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

RES = Path(__file__).resolve().parents[1] / "results"
R1 = RES / "r1"


def hu(x, dp=2, pct=False):
    if x is None:
        return "–"
    d = Decimal(repr(float(x)))
    if pct:
        d *= 100
    s = str(d.quantize(Decimal(1).scaleb(-dp), rounding=ROUND_HALF_UP))
    return "0" + s[2:] if s.startswith("-0") and set(s[2:]) <= set("0.") else s


def ci(lo, hi, dp=3, pct=False):
    return f"[{hu(lo, dp, pct)}, {hu(hi, dp, pct)}]"


def rcsv(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


core = json.loads((R1 / "r1_core.json").read_text(encoding="utf-8"))
lint = json.loads((R1 / "lint_full_diff.json").read_text(encoding="utf-8"))
tests = json.loads((R1 / "unit_tests.json").read_text(encoding="utf-8"))
sp = json.loads((R1 / "sp_variants.json").read_text(encoding="utf-8"))
rnd = rcsv(R1 / "rounding_check.csv")
man = rcsv(RES / "experiment_manifest.csv")
det = core["detection"]
LONG = []  # long-format csv rows


def rec(section, quantity, value, ci_lo=None, ci_hi=None, n=None, note=""):
    LONG.append({"section": section, "quantity": quantity, "value": value, "ci_lo": ci_lo,
                 "ci_hi": ci_hi, "n": n, "note": note})


L = []
w = L.append
w("# Revision R1: post-hoc analyses for RQ2/RQ3 (fault injection)\n")
w("All analyses here are **post-hoc (review R1)**, run on 2026-12-12 after the main analysis, "
  "on the frozen main-grid outputs (`results/main/runs`, 306 runs, n = 5,000 documents per "
  "corpus). They are logged in `docs/deviations.md` (section \"RQ2/RQ3 (fault injection): "
  "post-hoc (review R1)\"). None changes the pre-specified primary results. Rounding: every "
  "number is rounded once, half-up, from the shortest decimal representation of the stored "
  "value. Code: `code/r1_analyses.py`, `r1_lint.py`, `r1_run_tests.py`, `tests/test_reference.py`, "
  "`r1_sp_variants.py`, `r1_rounding.py`, `r1_report.py` (this file). Machine-readable output: "
  "`revision_R1.json`, `revision_R1.csv` (long format), `experiment_manifest.csv` and "
  "`results/r1/*`.\n")

# ------------------------------------------------------------------ 1 manifest
w("## 1. Experiment manifest\n")
w("`results/experiment_manifest.csv` has one row per run (306 rows) with run_id, fault_id, "
  "mutant_id, corpus, model, seed, parameter, reference_id, execution_status, output_changed, "
  "invariant_detected_primary and invariant_detected_sensitive (plus script, checks_run, "
  "seconds). \"Sensitive\" uses the pre-specified more sensitive thresholds (I3 10%, I4 40%); "
  "all other checks are unchanged.\n")
w("**9 error types (F1–F9) → 14 mutant scripts → 219 mutant runs.** F1 has two mutant scripts "
  "(F1g for LDA, F1b for BERTopic), F3 three (no_above 0.05, 0.1, 0.2) and F4 three (F4a, F4b, "
  "F4ab); the other six types have one each (1×2 + 1×3 + 1×3 + 6×1 = 14). With 7 reference "
  "scripts run on the same configurations (87 reference runs), the grid has 306 runs.\n")
w("| Pipeline (script) | Design | Reference runs | Mutant runs | Total | Mutant runs by id |")
w("|---|---|---:|---:|---:|---|")
for b in core["breakdown"]:
    name = "**Total**" if b["script"] == "TOTAL" else f"`{b['script']}`"
    w(f"| {name} | {b['design']} | {b['reference_runs']} | {b['mutant_runs']} | "
      f"{b['total_runs']} | {b['mutant_runs_by_id']} |")
    rec("1 manifest", f"runs {b['script']}", b["total_runs"],
        note=f"ref {b['reference_runs']}, mutant {b['mutant_runs']}")
bt = next(b for b in core["breakdown"] if b["script"] == "bertopic_topics")
f1 = sum(1 for r in man if r["fault_id"] == "F1")
f1g = sum(1 for r in man if r["mutant_id"] == "F1g")
f1b = sum(1 for r in man if r["mutant_id"] == "F1b")
w("")
w(f"- **BERTopic runs ({bt['total_runs']})** = 2 corpora (20NG, NSMC; IMDB was not run with "
  f"BERTopic) × 3 seeds × 3 variants (REF, F1b, F9) = {bt['reference_runs']} reference + "
  f"{bt['mutant_runs']} mutant runs. BERTopic used 3 seeds, LDA 5 (pre-specified, run time).")
w(f"- **F1 runs ({f1})** = F1g {f1g} (3 corpora × 2 k × 5 seeds) + F1b {f1b} (2 corpora × "
  "3 seeds).")
st = {}
for r in man:
    st[r["execution_status"]] = st.get(r["execution_status"], 0) + 1
w(f"- Execution status: {st.get('completed (returncode 0)', 0)} runs have a job-log record with "
  f"return code 0; {len(core['lost_job_records'])} runs have their output file but lost their "
  "job-log record in the concurrent-append race (deviation D8): "
  + ", ".join(f"`{x}`" for x in core["lost_job_records"])
  + ". The output file is written as the last step of each script, so these runs completed. "
  "No run failed.")
unch = [r["run_id"] for r in man if r["output_changed"] == "False"]
w(f"- Output unchanged vs its reference: {len(unch)} of 219 mutant runs ("
  + ", ".join(f"`{x}`" for x in unch) + "): F9 on English 20NG (the English model is the "
  "correct one there) and F2 with m = 5,000 on NSMC (vocabulary smaller than m).\n")
rec("1 manifest", "mutant runs with unchanged output", len(unch), n=219)

# ------------------------------------------------------------------ 2 F4
w("## 2. F4 lexicon sentiment, re-analysed\n")
w("What the code does (read from `code/ref/lexicon_sentiment.py` and `code/common.py`):\n")
w("- **Score 0** is classified **negative**: `pred = (score > 0)`; there is no neutral class. "
  "Documents whose matched tokens average exactly 0 therefore count as negative predictions. "
  "Reference runs contain such covered documents: "
  + "; ".join(f"{r['corpus'].upper()}/{r['lexicon']} {r['ref_covered_docs_with_score_exactly_0']}"
              for r in core["f4"] if r["variant"] == "F4a") + " (of 5,000).")
w("- **VADER is used as a lexicon only**: `common.load_lexicon('vader')` reads token → mean "
  "valence from `vader_lexicon.txt`; the document score is the mean valence of the matched "
  "content tokens (NN/JJ/VB/RB tags). `SentimentIntensityAnalyzer`, the compound score and "
  "VADER's negation, booster, capitalisation and punctuation rules are **not** used. Hu & Liu is "
  "a ±1 lexicon used the same way; KNU (NSMC) is looked up on Kiwi morphemes (VV/VA → form + "
  "\"다\").")
w("- Unmatched documents: reference = missing (NaN, excluded from accuracy and d); F4b = 0 "
  "(hence predicted negative).\n")
w("Definitions (all over the same 5,000 documents, gold labels balanced): (a) coverage = share of "
  "documents with ≥ 1 lexicon match; (b) conditional accuracy = accuracy over the documents the "
  "pipeline scored (the value the pipeline reports); (c) common-support accuracy = accuracy on "
  "documents with ≥ 1 match under both reference and variant; (d) correct-and-covered = share of "
  "**all** documents that have ≥ 1 match and are classified correctly; (e) Cohen's d (positive vs "
  "negative gold) on the common support. CIs: paired bootstrap over document IDs (1,000 "
  "resamples, seed 2026; same resample for reference and variant), percentile 95% CI of "
  "variant − reference. For F4ab a second common support is shown: documents with a score "
  "(non-missing) under both, which equals the reference-covered set because F4ab scores every "
  "document.\n")
w("| Corpus / lexicon | Variant | (a) Coverage ref → var | (b) Cond. acc. Δ [95% CI] | "
  "(c) Common-support acc. Δ [95% CI] (n) | (d) Correct-and-covered Δ [95% CI] | "
  "(e) d on common support ref → var, Δ [95% CI] |")
w("|---|---|---|---|---|---|---|")
for r in core["f4"]:
    cl = f"{r['corpus'].upper()} / {r['lexicon']}"
    w(f"| {cl} | {r['variant']} | {hu(r['ref_coverage'], 3)} → {hu(r['var_coverage'], 3)} | "
      f"{hu(r['diff_acc_conditional'], 3)} {ci(r['diff_acc_conditional_lo'], r['diff_acc_conditional_hi'])} | "
      f"{hu(r['diff_acc_cs'], 3)} {ci(r['diff_acc_cs_lo'], r['diff_acc_cs_hi'])} ({r['n_cs']:,}) | "
      f"{hu(r['diff_correct_and_covered'], 3)} {ci(r['diff_correct_and_covered_lo'], r['diff_correct_and_covered_hi'])} | "
      f"{hu(r['ref_d_cs'], 2)} → {hu(r['var_d_cs'], 2)}, {hu(r['diff_d_cs'], 2)} "
      f"{ci(r['diff_d_cs_lo'], r['diff_d_cs_hi'], 2)} |")
    if r["variant"] == "F4ab":
        w(f"| {cl} | F4ab, scored-by-both support | | | {hu(r['diff_acc_cs_scored'], 3)} "
          f"{ci(r['diff_acc_cs_scored_lo'], r['diff_acc_cs_scored_hi'])} ({r['n_cs_scored']:,}) | | "
          f"{hu(r['ref_d_cs_scored'], 2)} → {hu(r['var_d_cs_scored'], 2)}, "
          f"{hu(r['diff_d_cs_scored'], 2)} {ci(r['diff_d_cs_scored_lo'], r['diff_d_cs_scored_hi'], 2)} |")
    for k in ("coverage", "acc_conditional", "acc_cs", "acc_cs_scored", "correct_and_covered",
              "d_cs", "d_cs_scored"):
        rec("2 F4", f"{cl} {r['variant']} diff {k}", r[f"diff_{k}"], r[f"diff_{k}_lo"],
            r[f"diff_{k}_hi"], n=r["n_docs"], note=f"ref {r[f'ref_{k}']}, var {r[f'var_{k}']}")
w("")
g = {(r["corpus"], r["lexicon"], r["variant"]): r for r in core["f4"]}
a = g[("nsmc", "knu", "F4a")]
bb = g[("nsmc", "knu", "F4b")]
w("Reference values (for reading the table): conditional accuracy "
  + "; ".join(f"{r['corpus'].upper()}/{r['lexicon']} {hu(r['ref_acc_conditional'], 3)}"
              for r in core["f4"] if r["variant"] == "F4a")
  + "; correct-and-covered "
  + "; ".join(f"{r['corpus'].upper()}/{r['lexicon']} {hu(r['ref_correct_and_covered'], 3)}"
              for r in core["f4"] if r["variant"] == "F4a") + ".\n")
w("Reading: the accuracy drop of F4a is not only a selection effect. On documents scored by both "
  f"pipelines, NSMC accuracy still falls by {hu(a['diff_acc_cs'], 3)} "
  f"{ci(a['diff_acc_cs_lo'], a['diff_acc_cs_hi'])} (IMDB: "
  + ", ".join(f"{r['lexicon']} {hu(r['diff_acc_cs'], 3)}" for r in core["f4"]
              if r["variant"] == "F4a" and r["corpus"] == "imdb")
  + f"), and the share of all documents that are covered and correct falls by "
  f"{hu(-a['diff_correct_and_covered'], 3)} on NSMC (coverage {hu(a['ref_coverage'], 3)} → "
  f"{hu(a['var_coverage'], 3)}). F4b leaves every common-support quantity unchanged by "
  "construction; its effect is confined to the conditional accuracy, through the unmatched "
  f"documents now predicted negative (NSMC {hu(bb['diff_acc_conditional'], 3)} "
  f"{ci(bb['diff_acc_conditional_lo'], bb['diff_acc_conditional_hi'])}; IMDB "
  + ", ".join(f"{r['lexicon']} {hu(r['diff_acc_conditional'], 4)}" for r in core["f4"]
              if r["variant"] == "F4b" and r["corpus"] == "imdb")
  + ", because only "
  + " and ".join(f"{r['unmatched_docs']} ({r['lexicon']})" for r in core["i4ab"]
                 if r["variant"] == "REF" and r["corpus"] == "imdb")
  + " IMDB documents are unmatched).\n")

# ------------------------------------------------------------------ 3 unit tests
ref_t = tests["reference"]
w("## 3. Reference pipeline validation (unit tests)\n")
w("`code/tests/test_reference.py`: 12 tests (11 functions, one parametrised over two corpora) "
  "on hand-computable synthetic inputs. All invariant-check functions (I1–I9) are replaced by "
  "stubs before each script runs and no test reads a check result. Command: "
  f"`{tests['command']}` (pytest 9.2.0, Python 3.11.9).\n")
w("| Step | Test(s) | Hand-computed expectation |")
w("|---|---|---|")
w("| Topic id ↔ keywords (LDA) | `test_lda_topic_table_maps_ids_to_own_keywords` | fake model with "
  "known topics; row t shows topic t's words; 10 documents each; mean gold label 1.0 / 0.0 |")
w("| Weights equal model API (LDA) | `test_lda_weights_equal_model_api` | reported weights and "
  "keywords equal `show_topic()` of a real gensim model, value for value |")
w("| df filter (LDA) | `test_lda_df_filter_keeps_words_at_half_of_documents` | words in 10 of 20 "
  "documents are kept at no_above 0.5 (vocabulary 6) |")
w("| Term share over corpus total | `test_term_share_uses_corpus_total` | a: 3/5 = 0.6 with m = 1 "
  "(not 3/3); a, b, c = 0.6, 0.2, 0.2 with m = 3 |")
w("| Token vs substring count | `test_term_count_counts_tokens_not_substrings` | cat = 2, "
  "category = 2 (substring counting gives cat = 4) |")
w("| Lexicon scoring, unmatched → missing | `test_lexicon_scoring_unmatched_is_missing`, "
  "`test_lexicon_korean_dictionary_forms` | scores 2, −0.5, missing, 0, missing; n_scored 3; "
  "accuracy 1.0; score 0 → negative; Korean VA 좋 → 좋다 |")
w("| Permutation p with +1 | `test_perm_p_two_docs_is_one`, `test_perm_p_floor_and_value` | "
  "2 documents: p = 100/100 = 1; p = (exceed + 1)/(n_perm + 1) ≥ 1/2001; 4 documents: p ≈ 1/3 "
  "(within 0.05) |")
w("| Figure non-blank | `test_figure_png_not_blank` | > 1% non-white pixels in the saved PNG "
  "(own pixel count, not I8) |")
w("| Embedding model choice + BERTopic mapping | `test_bertopic_embedding_model_and_mapping` "
  "×2 | NSMC → paraphrase-multilingual-MiniLM-L12-v2 with language 'multilingual'; 20NG → "
  "all-MiniLM-L6-v2 with 'english'; row t shows `get_topic(t)` |")
w("")
w(f"**Result on the reference scripts: {ref_t['summary']}** (exit code {ref_t['exit_code']}).\n")
w("Exploratory: the same tests run with each mutant script in place of its reference "
  "(`K14_SCRIPT_OVERRIDE`). Every mutant fails at least one test:\n")
w("| Mutant | Result | Failing tests |")
w("|---|---|---|")
for mid, r in tests["mutants"].items():
    w(f"| {mid} | {r['summary']} | {', '.join(x.split('[')[0] + ('[' + x.split('[')[1].split('-')[0] + ']' if '[' in x else '') for x in r['failed'])} |")
    rec("3 unit tests", f"mutant {mid} failed tests", r["counts"].get("failed", 0),
        n=sum(r["counts"].values()))
rec("3 unit tests", "reference passed", ref_t["counts"].get("passed", 0),
    n=sum(ref_t["counts"].values()))
w("")
w("Caveats: on the tiny synthetic corpus the F3 filters remove every word, so F3 fails by an "
  "exception (not silently as in the real corpora). F7 fails the weights test by value (rounded "
  "weights); its failures on the two fake-model LDA tests come from the fake model having no "
  "`print_topics()`.\n")

# ------------------------------------------------------------------ 4 lint
w("## 4. Linter fairness: full message-set diff\n")
v = lint["versions"]
w(f"Versions: {v['pylint'].splitlines()[0]} (astroid {v['pylint'].splitlines()[1].split()[-1]}), "
  f"{v['ruff']}; Python 3.11.9. Configuration: pylint default (no pylintrc/pyproject/setup.cfg/"
  f"tox.ini in the code folder or its parents: {lint['config_files_found_on_path']}); ruff "
  "`--isolated` (no config files), default rules and `--select ALL`. Environment: "
  "PYTHONPATH = code folder, PYLINTHOME = `data/cache/pylint`, cwd = code folder. Exact commands "
  "and exit codes: `results/r1/lint_commands.txt`; all messages: `results/r1/lint_full_diff.json`.\n")
w("Commands (per file): `pylint --output-format=json <file>`; `ruff check --isolated --no-cache "
  "--output-format=json <file>`; `ruff check --isolated --no-cache --output-format=json --select "
  "ALL <file>`.\n")
w("Method: all messages of the mutant script were matched to the reference script's messages as "
  "a multiset on (reference-aligned line, code, message text with file names removed); the line "
  "alignment uses difflib so that a moved line does not create a spurious difference. A new "
  "message is classed **related** to the fault only if it is on a mutated line and is not a pure "
  "layout code.\n")
w("| Mutant | pylint: ref / mut / new | ruff default: ref / mut / new | ruff ALL: ref / mut / new "
  "| New messages (class) | Disappeared |")
w("|---|---|---|---|---|---|")
n_related = 0
for mid, e in lint["mutants"].items():
    cells = [f"{e[t]['n_ref']} / {e[t]['n_mut']} / {e[t]['n_new']}" for t in
             ("pylint", "ruff_default", "ruff_all")]
    news = [f"{t}: {x['code']}@{x['line']} ({x['classification']})" for t in
            ("pylint", "ruff_default", "ruff_all") for x in e[t]["new_messages"]]
    n_related += sum(x["classification"].startswith("candidate related") for t in e
                     for x in e[t]["new_messages"])
    gone = sum(e[t]["n_disappeared"] for t in e)
    w(f"| {mid} | {' | '.join(cells)} | {'; '.join(news) or 'none'} | {gone} |")
    rec("4 lint", f"{mid} new messages (all tools)", sum(e[t]["n_new"] for t in e))
w("")
w(f"Fault-related new messages over all 14 mutants and 3 tool settings: **{n_related}**. The only "
  "new messages are line-length messages on F7's mutated line (pylint C0301, ruff E501 under "
  "ALL). Disappeared messages (F4a, F4ab, F9 under ruff ALL) are E501 line-too-long messages "
  "on the reference's own long line that the mutation shortened. Exit codes do not separate "
  "reference from mutant: pylint returns 16 (convention messages only) and ruff ALL returns 1 "
  "for every reference and mutant script; ruff default returns 0 for all.\n")
w("**Positive control** (`results/r1/positive_control/pc_term_count.py`: the reference "
  "`term_count.py` plus `import os` (unused) and `print(undefined_total)`):\n")
w("| Tool | Exit ref → control | New messages | Unused import found | Undefined name found |")
w("|---|---|---|---|---|")
for t, e in lint["positive_control"].items():
    w(f"| {t} | {e['exit_ref']} → {e['exit_pc']} | "
      f"{', '.join(x['code'] + '@' + str(x['line']) for x in e['new_messages'])} | "
      f"{'yes' if e['detected_unused_import'] else 'no'} | "
      f"{'yes' if e['detected_undefined_name'] else 'no'} |")
    rec("4 lint", f"positive control {t} detected both",
        int(e["detected_unused_import"] and e["detected_undefined_name"]))
w("")
w("All three settings run and report both injected defects (pylint W0611 + E0602, exit 16 → 22; "
  "ruff F401 + F821), so the silence on the 14 mutants is not a tool failure.\n")

# ------------------------------------------------------------------ 5 checks
fa = det["false_alarm"]["primary"]
w("## 5. Invariant checks\n")
w(f"**False alarms:** {fa['k']}/{fa['n']} reference runs at the primary thresholds and "
  f"{det['false_alarm']['sensitive']['k']}/{det['false_alarm']['sensitive']['n']} at the "
  f"sensitive thresholds; Wilson 95% CI [0, {hu(fa['wilson95'][2], 3)}] "
  f"(upper bound {hu(fa['wilson95'][2], 1, True)}%). Per-script reference counts are small "
  "(e.g. 3 lexicon or 3 figure references), so per-check false-alarm rates are not estimated "
  "precisely.\n")
rec("5 checks", "false alarms primary", fa["k"], fa["wilson95"][1], fa["wilson95"][2], fa["n"],
    "Wilson 95%")
w("**Run level** (219 mutant runs; 215 whose output differs from the reference):\n")
w("| Thresholds | All mutant runs | Output-changed runs |")
w("|---|---|---|")
for lab in ("primary", "sensitive"):
    x, y = det["run_level"][f"{lab}|all_mutant_runs"], det["run_level"][f"{lab}|output_changed_runs"]
    w(f"| {lab} | {x['k']}/{x['n']} = {hu(x['wilson95'][0], 1, True)}% "
      f"{ci(x['wilson95'][1], x['wilson95'][2], 1, True)} | {y['k']}/{y['n']} = "
      f"{hu(y['wilson95'][0], 1, True)}% {ci(y['wilson95'][1], y['wilson95'][2], 1, True)} |")
    rec("5 checks", f"run-level detection {lab} all", x["wilson95"][0], x["wilson95"][1],
        x["wilson95"][2], x["n"], f"{x['k']}/{x['n']}")
    rec("5 checks", f"run-level detection {lab} output-changed", y["wilson95"][0],
        y["wilson95"][1], y["wilson95"][2], y["n"], f"{y['k']}/{y['n']}")
w("")
w("The run-level rate is dominated by how many runs each fault has in the grid (F3 90 runs, F4 "
  "9), so the fault-type view below is the more informative summary.\n")
w("**Fault-type level** (9 types):\n")
w("| Type | Runs | Output changed | Detected, primary | Detected, sensitive | Primary on changed runs |")
w("|---|---:|---:|---:|---:|---:|")
for t, e in det["by_fault_type"].items():
    w(f"| {t} | {e['runs']} | {e['output_changed']} | {e['primary_k']}/{e['runs']} | "
      f"{e['sensitive_k']}/{e['runs']} | {e['primary_changed_k']}/{e['output_changed']} |")
w("")
for lab in ("primary", "sensitive"):
    w(f"- {lab}: types with ≥ 1 run detected {det[f'fault_types_detected_any_run|{lab}']}/9; "
      f"types with every output-changed run detected "
      f"{det[f'fault_types_all_changed_runs_detected|{lab}']}/9; types with every run detected "
      f"{det[f'fault_types_all_runs_detected|{lab}']}/9.")
    rec("5 checks", f"fault types with >=1 run detected ({lab})",
        det[f"fault_types_detected_any_run|{lab}"], n=9)
    rec("5 checks", f"fault types with all changed runs detected ({lab})",
        det[f"fault_types_all_changed_runs_detected|{lab}"], n=9)
w("")
w("**What each check inspects** (verified in `code/checks.py` and the call sites in `code/ref/`; "
  "no check reads source code):\n")
w("| Check | Inspects | Rule | Class |")
w("|---|---|---|---|")
w("| I1 | displayed topic rows vs the fitted model's own keyword API for the same id "
  "(`show_topic` / `get_topic`) | any row differs | semantic consistency (output vs model) |")
w("| I2 | reported share denominator vs an independent recount of all tokens | ratio ≠ 1 | "
  "semantic consistency (independent recount) |")
w("| I3 | share of the 100 most frequent terms missing from the kept vocabulary | > 20% "
  "(10%, 30%) | threshold heuristic |")
w("| I4 | share of documents with ≥ 1 lexicon match (from match counts, not scores) | < 30% "
  "(20%, 40%) | threshold heuristic |")
w("| I5 | reported term counts vs token-boundary recount, aggregated | ratio > 1.05 | semantic "
  "consistency with a tolerance |")
w("| I6 | reported p-values vs the floor 1/(n_perm + 1) | any p below the floor | mathematical "
  "invariant (semantic consistency) |")
w("| I7 | the reported weight **values**: all multiples of 0.001, or tied weights within a "
  "topic | either holds | output-signature heuristic; it does **not** inspect whether "
  "`print_topics` is used |")
w("| I8 | grey-level standard deviation of the saved PNG | < 1.0 | artefact sanity check "
  "(fixed threshold) |")
w("| I9 | share of documents containing Hangul and the configured embedding-model name | > 50% "
  "Hangul and model not in the multilingual list | configuration check |")
w("")
w("Summary of the classes: semantic consistency / invariants I1, I2, I5, I6; threshold or "
  "signature heuristics I3, I4, I7, I8; configuration check I9.\n")
w("**Post-hoc exploratory checks I4a / I4b** (label: post-hoc (review R1), exploratory; not part "
  "of the primary results or Fig. 5):\n")
w("- I4a: matched-token ratio = lexicon matches found by the pipeline / lexicon matches when every "
  "token of the document (any part of speech) is looked up with the same key rules; flag if "
  "< 0.8 (threshold chosen post hoc, tunable). Also shown: noun share of the pipeline's matched "
  "tokens. The recount of the pipeline's matches equals the run's own `n_matched` in all 12 runs.")
w("- I4b: unmatched documents must be missing: flag if any document with 0 matches has a "
  "numeric score. This check reads the representation that F4b changes, so its detection is "
  "close to true by construction.\n")
w("| Corpus / lexicon | Run | I4a ratio | I4a flag | Noun share of matches | Unmatched docs | "
  "Unmatched with a numeric score | I4b flag | I4 (primary) |")
w("|---|---|---:|---|---:|---:|---:|---|---|")
for r in core["i4ab"]:
    w(f"| {r['corpus'].upper()} / {r['lexicon']} | {r['variant']} | "
      f"{hu(r['I4a_value_matched_ratio'], 3)} | {'flag' if r['I4a_flag'] else '–'} | "
      f"{hu(r['noun_share_of_matched_tokens'], 3)} | {r['unmatched_docs']:,} | "
      f"{r['unmatched_docs_with_numeric_score']:,} | {'flag' if r['I4b_flag'] else '–'} | "
      f"{'flag' if r['I4_primary_flag'] else '–'} |")
    rec("5 I4a/I4b", f"{r['corpus']}/{r['lexicon']} {r['variant']} I4a ratio",
        r["I4a_value_matched_ratio"], note=f"I4a {r['I4a_flag']}, I4b {r['I4b_flag']}")
ia = core["i4ab"]
refs = [r for r in ia if r["variant"] == "REF"]
w("")
w("Detection: I4a flags F4a "
  f"{sum(r['I4a_flag'] for r in ia if r['variant'] == 'F4a')}/3 and F4ab "
  f"{sum(r['I4a_flag'] for r in ia if r['variant'] == 'F4ab')}/3, not F4b (0/3, as expected); "
  f"I4b flags F4b {sum(r['I4b_flag'] for r in ia if r['variant'] == 'F4b')}/3 and F4ab "
  f"{sum(r['I4b_flag'] for r in ia if r['variant'] == 'F4ab')}/3. Combined (I4a or I4b): "
  f"{sum(r['I4a_flag'] or r['I4b_flag'] for r in ia if r['variant'] != 'REF')}/9 F4 runs. "
  f"False alarms on the 3 lexicon references: I4a {sum(r['I4a_flag'] for r in refs)}/3, I4b "
  f"{sum(r['I4b_flag'] for r in refs)}/3. Reference I4a ratios are "
  + ", ".join(hu(r["I4a_value_matched_ratio"], 3) for r in refs)
  + " against " + ", ".join(hu(r["I4a_value_matched_ratio"], 3) for r in ia
                            if r["variant"] == "F4a")
  + " for F4a, so the 0.8 threshold is not critical here, but it was set after seeing the data "
  "and has only 3 reference runs behind it. These checks apply only to the 12 lexicon runs, so "
  "the primary 0/87 false-alarm count and the primary detection results are unchanged.\n")

# ------------------------------------------------------------------ 6 SP variants
w("## 6. Semantic-preserving mutant variants (exploratory)\n")
w("Two new code expressions of the same fault for F1 (LDA), F2 and F5, written to "
  "`code/mutants_sp/` and run once on 20NG (n = 5,000; seed 1, k = 10 for LDA; m = 100 for F2) "
  "with the invariant checks inside the script as in the main grid. Outputs: "
  "`results/r1/sp_runs/`, `results/r1/sp_variants.json`.\n")
w("| Variant | Code change | Output changed vs reference | Identical to the original mutant | "
  "Target check (value) | Any check flags |")
w("|---|---|---|---|---|---|")
for vid, e in sp.items():
    tc = {"F1": "I1", "F2": "I2", "F5": "I5"}[e["fault"]]
    c = e["checks"][tc]
    w(f"| {vid} | {e['description']} | {'yes' if e['output_changed_vs_ref'] else 'no'} | "
      f"{'yes' if e['output_identical_to_original_mutant'] else 'no'} | {tc} "
      f"{'flag' if c['flag'] else 'no flag'} ({hu(c['value'], 3)}) | "
      f"{'yes' if e['any_check_flag'] else 'no'} |")
    rec("6 SP variants", f"{vid} detected", int(e["any_check_flag"]), note=f"{tc}={c['value']}")
w("")
w(f"Detected: {sum(e['any_check_flag'] for e in sp.values())}/{len(sp)}. I1 value = share of "
  "topic rows whose keywords differ from the model's (F1_v1 "
  f"{sp['F1_v1_modulo']['rows_with_wrong_keywords']}/10 rows, F1_v2 "
  f"{sp['F1_v2_sorted_position']['rows_with_wrong_keywords']}/10). The F2 and F5 variants "
  "reproduce the original mutant's output exactly (F2 inflation "
  f"{hu(sp['F2_v1_invocab_loop']['inflation_top_term'], 2)}, F5 overcount "
  f"{hu(sp['F5_v1_split']['aggregate_ratio'], 2)}). Caveat: F2_v2 has no denominator variable, "
  "so the denominator passed to I2 is the one implied by the reported table (count / share). "
  "The checks compare outputs with an independent recount or the model API, so they do not "
  "depend on how the faulty line is written; this is a small exploratory check (6 variants, "
  "one configuration), not a robustness estimate.\n")

# ------------------------------------------------------------------ 7 rounding
w("## 7. Rounding check (half-up)\n")
w("All quoted values re-derived from the stored raw values with one half-up rounding "
  "(`results/r1/rounding_check.csv`, " + str(len(rnd)) + " rows). Values that change:\n")
w("| Quantity | Raw | Previously quoted | Correct (half-up) | Where |")
w("|---|---|---|---|---|")
for r in rnd:
    if r["changed"] == "True":
        w(f"| {r['quantity']} | {r['raw']} | {r['previously_quoted']} | {r['half_up']} | {r['where']} |")
w("")
w("Checked and unchanged: " + "; ".join(f"{r['quantity']} {r['half_up']}" for r in rnd
                                         if r["previously_quoted"] and r["changed"] == "False")
  + ".\n")
D5 = json.loads((RES.parents[1] / "mine" / "results" / "summary.json").read_text(
    encoding="utf-8"))["per_detector"]["D5"]
_p, _nl = D5["precision"], D5["precision"]["notebook_level"]
w(f"Note on the RQ1 D5 row: the earlier Fig. 5 caption quoted 2.8% (share × instance-level "
  f"precision {_p['tp']}/{_p['n_labeled']}, = {hu(D5['share'] * _p['precision'], 1, True)}%). "
  f"The RQ1 revision (mine `revision_R1.md`, item R1-3) redefined the adjusted share at the "
  f"notebook level ({_nl['n_notebooks_tp']}/{_nl['n_notebooks_labelled']}), which gives "
  f"{hu(D5['precision_adjusted_share'], 1, True)}% [MC 95% CI "
  f"{hu(D5['precision_adjusted_ci95_mc'][0], 1, True)}, "
  f"{hu(D5['precision_adjusted_ci95_mc'][1], 1, True)}] with rater 1's labels. The new Fig. 2 and "
  "its caption show the two-rater range instead (mine `rater_range_R1.json`; see figure_notes.md).\n")
for r in rnd:
    rec("7 rounding", r["quantity"], r["half_up"], note=f"raw {r['raw']}; was {r['previously_quoted']}")

# ------------------------------------------------------------------ 8 figures
w("## 8. Figures re-exported in citation order\n")
w("`S14_Figure/make_figures.py --v2` writes `S14_Figure/figures_v2/` (PNG 600 dpi + PDF). "
  "Mapping old → new: Fig1 → Fig.1 (overview), Fig5 → Fig.2 (RQ1 prevalence), Fig2 → Fig.3 (F2), "
  "Fig3 → Fig.4 (F3), Fig4 → Fig.5 (detection). Content changes: the RQ1 figure (new Fig. 2) "
  "shows the flagged share (Wilson 95% CI) and the notebook-level precision-adjusted share as "
  "a two-rater range (lower = TP by both raters, upper = TP by either; Monte Carlo 95% intervals; "
  "from mine `rater_range_R1.json`, post-hoc review R1). The detection figure (new Fig. 5) keeps the primary "
  "pre-specified results only; the Wilson upper bound for 0/87 and the post-hoc I4a/I4b are "
  "reported in the caption/text, not in the figure. `figures/` (v1) is left unchanged.\n")

(RES / "revision_R1.md").write_text("\n".join(L) + "\n", encoding="utf-8")
with open(RES / "revision_R1.csv", "w", encoding="utf-8", newline="") as fh:
    wr = csv.DictWriter(fh, fieldnames=list(LONG[0]))
    wr.writeheader()
    wr.writerows(LONG)
(RES / "revision_R1.json").write_text(json.dumps({
    "label": "post-hoc (review R1)", "manifest_breakdown": core["breakdown"],
    "lost_job_records": core["lost_job_records"], "f4": core["f4"], "detection": det,
    "i4ab": core["i4ab"], "wilson_upper_0_of_87": core["wilson_upper_0_of_87"],
    "unit_tests": tests, "lint": {k: lint[k] for k in ("versions", "config_files_found_on_path",
                                                       "mutants", "positive_control")},
    "semantic_preserving_variants": sp, "rounding": rnd}, indent=1, ensure_ascii=False,
    default=str), encoding="utf-8")
print("wrote revision_R1.md", len(L), "lines;", len(LONG), "csv rows")
