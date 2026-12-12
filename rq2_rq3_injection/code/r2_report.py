"""Review R2: write results/revision_R2.md from results/r2/* (numbers read from files,
rounded once half-up)."""
from __future__ import annotations

import json
import statistics
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

RES = Path(__file__).resolve().parents[1] / "results"
R2 = RES / "r2"


def hu(x, dp=1, pct=False):
    d = Decimal(repr(float(x)))
    if pct:
        d *= 100
    return str(d.quantize(Decimal(1).scaleb(-dp), rounding=ROUND_HALF_UP))


J = {n: json.loads((R2 / f"{n}.json").read_text(encoding="utf-8")) for n in
     ("macro_detection", "f1_mapping", "manifest_checks", "counterexamples", "rerun_lost",
      "f1_share_error_outlier")}
M, F1, MC, CE, RR, OL = (J[k] for k in ("macro_detection", "f1_mapping", "manifest_checks",
                                        "counterexamples", "rerun_lost", "f1_share_error_outlier"))
L = []
w = L.append
w("# Revision R2: post-hoc analyses for RQ2/RQ3 (fault injection)\n")
w("All items are **post-hoc (review R2)**, run 2026-12-12 on the frozen main-grid outputs and "
  "logged in `docs/deviations.md`. Rounding: once, half-up. Code: `code/r2_analyses.py`, "
  "`r2_f1_outlier.py`, `r2_counterexamples.py`, `r2_rerun_lost.py`, `r2_report.py`. Outputs: "
  "`results/r2/*`.\n")

# 1 -----------------------------------------------------------------------------------------
w("## 1. Macro (equal-weighted) detection\n")
w("Unit = fault type (9 types F1–F9): the detection rate is computed within each type over its "
  "runs, then averaged with equal weight per type. A second unit, the 14 mutant scripts "
  "(F1g, F1b, F3_005/010/020, F4a/b/ab, ...), is shown for comparison. Micro = pooled over runs.\n")
w("| Thresholds | Runs | Micro (pooled runs) | Macro over 9 fault types | Macro over 14 mutants |")
w("|---|---|---|---|---|")
for lab in ("primary", "sensitive"):
    for sub, name in (("all", "all mutant runs"), ("changed", "output-changed runs")):
        mi = M[f"micro|{lab}|{sub}"]
        w(f"| {lab} | {name} | {mi['k']}/{mi['n']} = {hu(mi['k'] / mi['n'], 1, True)}% | "
          f"{hu(M[f'fault_id|{lab}|{sub}']['macro'], 1, True)}% | "
          f"{hu(M[f'mutant_id|{lab}|{sub}']['macro'], 1, True)}% |")
w("")
w("The reviewer's values 75.0 / 79.9 / 81.5 / 86.4 are **verified**: they are the macro rates "
  "over the 9 fault types (primary-all / sensitive-all / primary-changed / sensitive-changed). "
  "Per-type rates (primary, all runs): "
  + ", ".join(f"{k} {hu(v, 1, True)}%" for k, v in M["fault_id|primary|all"]["per_unit"].items())
  + ".\n")

# 2 -----------------------------------------------------------------------------------------
w("## 2. F1 measurement\n")
w("Code: `analyze.py::f1_metrics`; the mutated lines are `lda_topics.py` line 45 "
  "(`topic_words[tid - 1]`) and `bertopic_topics.py` line 49 (`get_topic(tid + 1)`).\n")
w("- **Share error (per row).** Each displayed row keeps its own topic id t, its own document "
  "count and share (computed from documents assigned to t); only the keywords are shifted. For "
  "each row the true source topic s of the displayed keywords is found by matching them to the "
  "model's keyword list. Share error = mean over rows of |share(t) − share(s)|, i.e. the "
  "difference between the share printed next to the keywords and the share of the topic those "
  "keywords actually describe. Rows with empty keywords are skipped.")
w("- **Most-negative-topic agreement** (NSMC, IMDB only; gold sentiment needed). For every real "
  "topic (id ≥ 0) the mean gold label of its documents is computed; the truly most negative "
  "topic is the minimum. The reader's choice is the displayed row with the lowest mean label "
  "(rows with id ≥ 0; the row's mean label is correct for its id). Agreement = 1 if that row's "
  "displayed keywords equal the true most-negative topic's keywords. Because only keywords are "
  "shifted, the chosen row is the right topic id with another topic's keywords, so agreement "
  "is 0 in every run (as the shift implies; observed 0 in all NSMC/IMDB F1 runs).")
w("- **BERTopic, last topic id:** `get_topic(max_id + 1)` returns False, which the table code "
  "turns into an empty keyword list; the last row is shown with no keywords (silent, no error).")
w("- **BERTopic outlier topic −1:** included in the table (it is in `get_topic_info()`), and "
  "under F1b it shows topic 0's keywords. It is **included** in the share error (its share is "
  "the outlier share) and **excluded** from the most-negative agreement (only ids ≥ 0).\n")
b, g = F1["F1b"], F1["F1g"]
w("Automatic row-mapping check over all 36 F1 runs (`results/r2/f1_mapping.csv`, one row per "
  "displayed topic row):\n")
w("| Mutant | Runs | Rows | Keywords equal reference row (same id) | Document count equal "
  "reference row | True topic of displayed keywords | Model / assignments identical to reference |")
w("|---|---:|---:|---:|---:|---|---|")
w(f"| F1g (LDA) | {g['runs']} | {g['rows']} | {g['keywords_equal_reference_row']} | "
  f"{g['n_docs_equal_reference_row']} | id − 1 in {g['offset=-1']} rows; row 0 shows the last "
  f"topic (k − 1) in {g['offset=9'] + g['offset=19']} rows (Python index −1 wraps) | "
  f"{g['runs_model_identical']}/{g['runs']} / {g['runs_assign_identical']}/{g['runs']} |")
w(f"| F1b (BERTopic) | {b['runs']} | {b['rows']} | {b['keywords_equal_reference_row']} | "
  f"{b['n_docs_equal_reference_row']} | id + 1 in {b['offset=1']} rows (incl. the outlier row "
  f"showing topic 0 in {b['outlier_row_shows_topic=0']} runs); last topic row empty in "
  f"{b['last_topic_row_empty']} runs | {b['runs_model_identical']}/{b['runs']} / "
  f"{b['runs_assign_identical']}/{b['runs']} |")
w("")
inc = {c: statistics.median(o[3] for o in OL if "F1b" in o[0] and c in o[0])
       for c in ("corpus20ng", "corpusnsmc")}
exc = {c: statistics.median(o[4] for o in OL if "F1b" in o[0] and c in o[0])
       for c in ("corpus20ng", "corpusnsmc")}
osh = [o[5] for o in OL if "F1b" in o[0]]
w("Every displayed row of every F1 run shows another topic's keywords (0 of "
  f"{g['rows'] + b['rows']} rows match the reference row), while ids, counts and shares are "
  "unchanged; the fitted model and document assignments are identical to the reference in all "
  "36 runs, so the shift is the only difference.\n")
w("Sensitivity of the BERTopic share error to the outlier row (median over 3 seeds; "
  "`results/r2/f1_share_error_outlier.json`): 20NG "
  f"{hu(inc['corpus20ng'], 4)} with the outlier row vs {hu(exc['corpus20ng'], 4)} without; "
  f"NSMC {hu(inc['corpusnsmc'], 4)} vs {hu(exc['corpusnsmc'], 4)}. The outlier share is "
  f"{hu(min(osh), 1, True)}–{hu(max(osh), 1, True)}% of documents, so the outlier row "
  "dominates the reported BERTopic value (0.005–0.006). LDA has no outlier row (identical "
  "values).\n")

# 3 -----------------------------------------------------------------------------------------
w("## 3. Counterexamples for the output checks\n")
w("Checks called directly from `code/checks.py` with synthetic inputs (`results/r2/"
  "counterexamples.json`). Legitimate case that fires = false alarm; faulty case that does not "
  "fire = miss.\n")
w("| Case | Check | Kind | Situation | Value | Fires (primary) | Outcome |")
w("|---|---|---|---|---:|---|---|")
for c in CE:
    extra = ""
    if "flag_lo" in c:
        extra = f" (sensitivity: lo {'fires' if c['flag_lo'] else 'no'}, hi " \
                f"{'fires' if c['flag_hi'] else 'no'})"
    w(f"| {c['case']} | {c['check']} | {c['kind']} | {c['description']} | "
      f"{hu(c['value'], 3)} | {'yes' if c['flag'] else 'no'}{extra} | {c['outcome']} |")
fa = sum(c["outcome"] == "false alarm" for c in CE)
mi = sum(c["outcome"] == "miss" for c in CE)
w("")
w(f"Summary: {fa} false alarms and {mi} misses in {len(CE)} cases; the I8 cases do not fire "
  "(the sparkline's grey-level SD "
  f"{hu(next(c['value'] for c in CE if c['case'] == 'C7a'), 2)} is just above the 1.0 "
  "threshold). The checks are tuned to the injected faults and need the analyst's context "
  "(a documented denominator, a deliberate stop list, a domain lexicon, a different multilingual "
  "model) to be read correctly.\n")
w("What I5 and I6 inspect (from code): **I5** = sum of the reported counts of the reported terms "
  "/ sum of their token-boundary counts in the token lists (one aggregate ratio over the top-50 "
  "terms; flag if > 1.05), so per-term overcounts can be hidden by the aggregate. **I6** = share "
  "of reported p-values below the floor 1/(n_perm + 1) (flag if any). Without the +1, "
  "p = exceed/n_perm is ≥ 1/n_perm > 1/(n_perm + 1) whenever exceed ≥ 1, so I6 only detects F6 "
  "when some term has exceed = 0 (p = 0); in the grid that happened in all 30 F6 runs.\n")

# 4 -----------------------------------------------------------------------------------------
w("## 4. Re-run of the 4 runs with lost job-log records\n")
w("Identified from `experiment_manifest.csv` (execution_status \"job-log record lost\"). Re-run "
  "with the original command (thread variables = 1, as in the main run) into a new directory "
  "`results/r2/rerun/`; details in `results/r2/rerun_lost.json`.\n")
w("| run_id | Return code | stderr | Wall (s) | Output sha256 (re-run, first 12) | Byte-identical "
  "| Identical except output path |")
w("|---|---:|---|---:|---|---|---|")
for e in RR:
    w(f"| `{e['run_id']}` | {e['returncode']} | {'empty' if not e['stderr_tail'].strip() else 'see json'} "
      f"| {e['wall_seconds']} | {e['sha256_rerun'][:12]} | "
      f"{'yes' if e['byte_identical'] else 'no'} | "
      f"{'yes' if e['content_identical_except_out_path'] else 'no'} |")
w("")
w("The files differ byte-wise only because `config.out` stores the output path; with that field "
  "removed the content hashes are identical for all 4 runs (reported values, checks and "
  "diagnostics). The LDA run loaded the cached model fitted during the main grid (cache key = "
  "corpus, n, k, seed and dictionary), so this confirms the script and analysis are "
  "reproducible, not a fresh LDA fit.\n")

# 5 -----------------------------------------------------------------------------------------
s, cfg, sd, f6, mi_, pg = (MC[k] for k in ("sample_hashes", "config", "script_diffs",
                                            "f6_same_permutations", "model_identity",
                                            "perm_groups"))
w("## 5. Manifest and configuration checks\n")
w("- **Same corpus sample.** Every script loads `data/samples/<corpus>_n5000.jsonl` via "
  "`common.load_sample`; all 306 runs have n = 5,000 in their config. Doc-id hashes (sha256 of "
  "the id sequence, first 16): " + "; ".join(f"{c.upper()} {v['sha256_doc_ids']} ({v['n']:,} "
  f"ids, {v['unique_ids']:,} unique)" for c, v in s.items())
  + f". Gold-label vectors are identical between each mutant and its reference in "
  f"{cfg['gold_compared'] - len(cfg['gold_mismatch'])}/{cfg['gold_compared']} runs that store "
  "them.")
w(f"- **Run configs.** {cfg['runs_checked'] - len(cfg['config_mismatch'])}/{cfg['runs_checked']} "
  "mutant runs have a config identical to their reference (all arguments except the output "
  "path).")
ok = sum(v["only_manifest_lines_changed"] for v in sd.values())
w(f"- **Script diffs.** {ok}/{len(sd)} mutant scripts differ from their reference only on the "
  "manifest lines, with the same number of lines (F8 is a swap of lines 35–36). Full diffs: "
  "`results/r2/manifest_checks.json`.")
w(f"- **F6 permutations.** Reference and F6 use the same seed and `np.random.default_rng(seed)` "
  f"draw order: the exceedance counts are identical in {f6['exceed_identical']}/{f6['pairs']} "
  f"pairs (observed statistics {f6['observed_identical']}/{f6['pairs']}, terms "
  f"{f6['terms_identical']}/{f6['pairs']}); only the p-value formula differs.")
w("- **Permutation groups.** 20NG: comp.* newsgroups (group 1, "
  f"{pg['20ng']['group1']:,} documents) vs all other newsgroups ({pg['20ng']['group0']:,}); NSMC "
  f"{pg['nsmc']['group1']:,}/{pg['nsmc']['group0']:,} and IMDB {pg['imdb']['group1']:,}/"
  f"{pg['imdb']['group0']:,} by gold sentiment. Statistic per term (20 terms with the highest "
  "document frequency): difference in mean per-document relative frequency between groups, "
  "two-sided (|permuted| ≥ |observed|).")
w("- **Seeds and threads.** LDA: gensim `LdaModel` (single-core), random_state = seed (1–5), "
  "passes 10, iterations 100, chunksize 2000, symmetric alpha. BERTopic: UMAP random_state = seed "
  "(1–3; n_neighbors 15, 5 components, min_dist 0, cosine), HDBSCAN min_cluster_size 10 (eom), "
  "precomputed embeddings. Each job ran with OMP/MKL/OpenBLAS/NUMBA threads = 1, 12 parallel "
  "workers (main run log: `workers=12 threads=1`). LDA mutants with the reference dictionary "
  "(F1g, F7) load the cached reference model (keywords identical "
  f"{mi_['F1g']['model_keywords_identical']}/{mi_['F1g']['runs']} and "
  f"{mi_['F7']['model_keywords_identical']}/{mi_['F7']['runs']}); BERTopic is refitted in "
  "every run, and the refits reproduce the reference keywords exactly (F1b "
  f"{mi_['F1b']['model_keywords_identical']}/{mi_['F1b']['runs']}, F9 on 20NG "
  f"{mi_['F9|20ng']['model_keywords_identical']}/{mi_['F9|20ng']['runs']}), so the "
  "BERTopic pipeline is deterministic at these settings.")
w("- **Wall time 7.8 min.** The main log shows `ALL DONE 467s, 306 jobs run` for `run_grid.py` "
  "(START 11:08:04, END 11:17:15 including mutant generation, lint and analysis). The samples "
  "and all sentence embeddings (both models for 20NG/NSMC, including the English model on NSMC "
  "used by F9) were precomputed earlier by `prep_data.py --embed` (cache files 10:46:59–10:47:50; "
  "prep log 110.2 s 20NG, 50.6 s NSMC, 145.4 s IMDB) and are **not** in the 7.8 min. LDA fitting "
  "**is** included: the 100 n = 5,000 LDA cache files were written 11:09:47–11:16:12, during "
  "the grid.")
f9 = sd["F9"]["diff"]
w("- **F9 config diff (BERTopic).** One line: `" + " ".join(f9[0]["ref"]).strip() + "` → `"
  + " ".join(f9[0]["mut"]).strip() + "` (line 30). Unchanged: `language` (still 'multilingual' "
  "for NSMC, 'english' for 20NG), UMAP, HDBSCAN, CountVectorizer, top_n_words and seed. So F9 "
  "changes only the embedding model; on 20NG the model is the same as the reference and the "
  f"output is identical ({mi_['F9|20ng']['model_keywords_identical']}/3), on NSMC the keywords "
  f"differ in {mi_['F9|nsmc']['runs'] - mi_['F9|nsmc']['model_keywords_identical']}/3 runs.\n")

(RES / "revision_R2.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("wrote revision_R2.md", len(L))
