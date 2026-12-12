# Deviations and implementation decisions: fault-injection experiment (RQ2/RQ3)

Reference point: analysis plan committed 2026-12-12 11:07:28 KST (private repo, commit 0da6383).
Main grid launched 2026-12-12 11:08:04 KST. All times KST; times come from file
modification times and run logs in `rq2_rq3_injection/`.

| # | Time (KST) | Before/after commit | Decision | Reason | Effect on analysis |
|---|---|---|---|---|---|
| D1 | 2026-12-12 ~10:20 (mutant spec written); verified in pilot 10:33-10:44 | Before (pilot) | F1 for LDA (gensim) uses `topic_words[tid - 1]`, i.e. a one-position shift that stays silent because Python index -1 wraps to the last topic. BERTopic F1 uses `get_topic(tid + 1)` as specified. | A literal `id + 1` lookup on a gensim topic list raises IndexError at the last topic, so the run would fail with an error message and not be a silent error. | Kept. Both versions displace every row's keywords by one topic; reported separately as F1g and F1b. |
| D2 | 2026-12-12 ~10:19 (figure script); verified in pilot 10:33-10:44 | Before (pilot) | F8 (show before savefig) runs under the Jupyter inline backend (`matplotlib-inline`), with `ipython` and `matplotlib-inline` added to the venv. | In a plain script the Agg backend's `show()` does nothing, so the fault would not appear. The inline backend closes the figure on `show()`, as in the notebook setting the fault comes from. | Kept. Single deterministic demo per corpus. |
| D3 | 2026-12-12 10:17:48 | Before (pilot) | torch upgraded from the pinned 2.5.1 (CPU) to 2.15.0+cpu. | transformers 5.27.1 (pulled in by sentence-transformers 6.3.0) needs torch >= 2.6 and disables itself on 2.5.1. | Kept. CPU only; exact versions in `inject\results\env.txt`. |
| D4 | 2026-12-12 ~10:31 (between pilot runs) | Before (pilot) | The BERTopic reference sets `language="multilingual"` for NSMC (`"english"` for 20NG). | BERTopic's default `language="english"` removes all non-ASCII characters before c-TF-IDF, so Korean topics come out with empty keyword strings. The pilot reference run without the setting produced only empty keywords for NSMC. | Kept. The default-language behaviour is reported as an exploratory observation (D7). |
| D5 | Code written 2026-12-12 10:45:16, first rendered in pilot analysis 11:05:34; not part of the committed plan | After commit (treated as post-commit) | F3 noise floor: matched Jaccard (Hungarian) between reference LDA runs that differ only in seed, per corpus and k. | In the pilot, removing a single word from NSMC's 120-word vocabulary still gave a matched Jaccard of 0.14, so F3's Jaccard partly reflects seed instability of LDA. | Exploratory sensitivity analysis only; does not change the pre-specified F3 measures. |
| D6 | 2026-12-12 ~11:10 (during main run, before main analysis) | After commit | F1 mean absolute share error: point estimate with IQR over seeds, no bootstrap CI. Bootstrap CIs kept for all other key effect measures. | Percentile bootstrap CIs of a mean absolute difference are biased upward; in the pilot they did not cover the point estimate. | Reporting change only. |
| D7 | 2026-12-12 11:20-11:22, run after the main grid | After commit | Exploratory run: BERTopic reference for NSMC with the default `language="english"` (seeds 1-3, n = 5,000); keywords compared with the main-run reference. | Records the silent failure found in D4 with real numbers. | Exploratory observation; not one of the injected faults F1-F9 and not counted in RQ3. |
| D8 | 2026-12-12 11:17-11:20 | After commit | Job-log reader made tolerant of records that share a line; a lock added to the runner's log writer. | Parallel threads appended to `results\main\jobs.jsonl` without a lock: 4 of 306 runtime records were lost and the launcher's analysis step stopped on a parse error. All 306 output files exist and the scripts write them only on successful completion. | No effect on results; runtimes for those 4 runs are missing from the per-job statistics. |

Reporting conventions confirmed after the commit (not deviations in method):
- Detection rates are reported both over all mutant runs and over runs whose reported output
  differs from the reference (non-equivalent runs, e.g. F9 on 20NG and F2 with m above the
  vocabulary size are equivalent).
- I3 (10/20/30%) and I4 (20/30/40%) sensitivity thresholds are reported explicitly, as
  pre-specified.

- [RQ1 timing, recorded 2026-12-12 12:15] The main notebook download started at 11:06:45 KST, 43 s before the plan commit was pushed (11:07:28). Downloading does not compute outcomes; detection and precision sampling ran 12:05-12:07, after the commit. The main search (10:35-10:55) ran before the commit by design (it does not touch outcomes).
- [RQ1 precision] Strict precision (TP labelled medium/high confidence only) was added after seeing the labels as a sensitivity analysis (not pre-specified). D2 failed its precision check (0/30) and is reported as a failed detector; no tightened version is used for confirmatory results.

## RQ1 (repository mining): post-hoc (review R1)

Recorded 2026-12-12 12:43 KST. These were all run after the main RQ1 analysis, on the frozen main data (N = 3,130 unique notebooks), and are reported in `mine\results\revision_R1.md`. Code: `mine\code\revision_r1.py` and `mine\code\revision_r1_md.py`. None changes the pre-specified detectors, sample or labels.

| # | Analysis | Label | Effect |
|---|---|---|---|
| R1-1 | Rounding fixed in `analyze.py`. Raw values are kept in `summary.json` and rounded once, half-up, at the shown precision. `tables.md` regenerated (7 displayed cells changed; list in `revision_R1_rounding_changes.csv`). | post-hoc (review R1) | Reporting only |
| R1-2 | Wilson 95% intervals for zero counts (D1, D6), D9 precision 2/2, and D9 among the 105 notebooks with Korean text data | post-hoc (review R1) | Reporting only |
| R1-3 | Precision-adjusted share redefined at the notebook level (labelled notebook = TP if >= 1 labelled instance is TP). The 95% interval comes from Monte Carlo over Jeffreys Beta posteriors (100,000 draws, seed 2026) and replaces the product of Wilson bounds in `tables.md`. An overall any-detector adjusted share is not identifiable and is not reported. | post-hoc (review R1) | Changes the adjusted-share column |
| R1-4 | Sampling-flow table per query family, and the explanation of 4,004 targets vs 3,696 files (cross-family overlap) | post-hoc (review R1) | Reporting only |
| R1-5 | Repository dependence: repository-cluster bootstrap (2,000 resamples, seed 2026), plus a sensitivity analysis that collapses identical flagged cells | post-hoc (review R1) | Sensitivity only |
| R1-6 | Flag rates in per-cell-fallback notebooks vs whole-notebook parses | post-hoc (review R1) | Sensitivity only |
| R1-7 | Synthetic detection sensitivity: `detect.py` run on the RQ2 reference and mutant scripts, plus semantic-preserving variants of F1b, F2 and F5 | post-hoc (review R1), exploratory | Exploratory only |
| R1-8 | Five anonymised example excerpts from TP-labelled instances | post-hoc (review R1) | Illustration only |

## RQ2/RQ3 (fault injection): post-hoc (review R1)

Recorded 2026-12-12 12:56 KST. All run after the main analysis on the frozen main-grid outputs (306 runs); reported in `inject\results\revision_R1.md` (+ `revision_R1.json`, `revision_R1.csv`, `experiment_manifest.csv`, `results\r1\*`). Code: `inject\code\r1_analyses.py`, `r1_lint.py`, `r1_run_tests.py`, `tests\test_reference.py`, `r1_sp_variants.py`, `r1_rounding.py`, `r1_report.py`. None changes the pre-specified mutants, grid, checks, thresholds or primary results.

| # | Analysis | Label | Effect |
|---|---|---|---|
| R1-I1 | Run manifest (one row per run) and breakdown table summing to 306 (87 reference, 219 mutant); 9 error types vs 14 mutant scripts | post-hoc (review R1) | Reporting only |
| R1-I2 | F4 re-analysis: coverage, conditional accuracy, common-support accuracy, correct-and-covered rate over all documents, Cohen's d on common support; paired bootstrap over document IDs (1,000, seed 2026) of variant − reference; IMDB F4ab included; two common-support definitions for F4ab | post-hoc (review R1) | Adds secondary F4 measures; the pre-specified F4 measures are unchanged |
| R1-I3 | Unit tests of the reference pipelines on synthetic inputs (12 tests; I1–I9 stubbed out); exploratory re-run of the same tests on each mutant | post-hoc (review R1) | Validation only |
| R1-I4 | Linter fairness: full message-set diff (pylint, ruff default, ruff ALL) between reference and mutant, related/unrelated classification; positive control (unused import + undefined name) | post-hoc (review R1) | Supplements the pre-specified line-level linter outcome, which is unchanged |
| R1-I5 | Wilson 95% upper bound for 0/87 false alarms; detection at run level and fault-type level; classification of I1–I9 by what they inspect | post-hoc (review R1) | Reporting only |
| R1-I5b | New exploratory checks I4a (matched-token ratio vs all-POS lookup, flag < 0.8, threshold set after seeing the data) and I4b (unmatched documents must be missing) on the 12 lexicon runs | post-hoc (review R1), exploratory | Text only; not in Fig. 5 and not part of the primary detection or false-alarm counts |
| R1-I6 | Six semantic-preserving mutant variants (F1, F2, F5; two each) run once on 20NG (seed 1, k = 10; m = 100); for F2_v2 the denominator passed to I2 is the one implied by the reported table | post-hoc (review R1), exploratory | Exploratory only |
| R1-I7 | Rounding re-check with one half-up rounding: F5 20NG 1.63 → 1.62; F7 English minimum 38% → 39%; F3 20NG 36.2% → 36.3%; Wilson upper bound 0.04 → 0.042; RQ1 D5 adjusted share in the old Fig5 caption 2.8% → 3.6% (definition changed in RQ1 R1-3) | post-hoc (review R1) | Corrects quoted values |
| R1-I8 | Figures re-exported in citation order to `S14_Figure\figures_v2` (old Fig5 → Fig. 2, Fig2 → Fig. 3, Fig3 → Fig. 4, Fig4 → Fig. 5); RQ1 figure reads the revised RQ1 summary (notebook-level precision, MC interval); captions updated in `figure_notes.md` | post-hoc (review R1) | Presentation only |
| R1-9 | Two-rater range of the notebook-level adjusted share (recorded 2026-12-12 12:59 KST). Rater 2 is an independent, blind rater from a different model family (`mine\rater2\rater2_labels.csv`, IND = not TP). Four schemes: (a) rater 1, (b) rater 2, (c) lower bound = TP by both raters, (d) upper bound = TP by either rater. Same method as R1-3 (Monte Carlo over Jeffreys Beta posteriors, 100,000 draws, seed 2026). Output: `mine\results\rater_range_R1.json` and the 'Two-rater range' section of `revision_R1.md`. Code: `mine\code\rater_range_r1.py`. | post-hoc (review R1) | Sensitivity only; rater-1 values unchanged |

## RQ2/RQ3 (fault injection): post-hoc (review R2)

Recorded 2026-12-12 KST. Run on the frozen main-grid outputs; reported in `inject\results\revision_R2.md` (outputs `inject\results\r2\*`; code `inject\code\r2_*.py`). None changes the pre-specified mutants, grid, checks, thresholds or primary results.

| # | Analysis | Label | Effect |
|---|---|---|---|
| R2-1 | Macro (equal-weighted) detection over the 9 fault types and over the 14 mutant scripts, primary/sensitive, all/output-changed runs; compared with the micro rates | post-hoc (review R2) | Reporting only |
| R2-2 | F1 measurement documented from code; automatic row-mapping check over all 36 F1 runs; sensitivity of the BERTopic share error to the outlier row (−1) | post-hoc (review R2) | Reporting only; shows the BERTopic share error is driven by the outlier row |
| R2-3 | Synthetic counterexamples for checks I2–I9 (10 cases) | post-hoc (review R2), exploratory | Limits of the checks; no change to results |
| R2-4 | Re-run of the 4 runs with lost job-log records into `results\r2\rerun\`; outputs compared with the originals | post-hoc (review R2) | Verification only |
| R2-5 | Manifest/configuration checks: sample doc-id hashes, config and script diffs, F6 permutation identity, permutation groups, seeds/threads, wall-time scope, F9 config diff | post-hoc (review R2) | Verification only |
| R2-6 | Figures re-exported for manuscript R2 to `S14_Figure\figures_v3` (Fig1, Fig2 = F2, Fig3 = F3, FigS1 = RQ1 two-rater labeling range, FigS2 = detection); FigS1 legend reworded to "labeling range, lower/upper end"; `figure_notes.md` v3 section | post-hoc (review R2) | Presentation only |
| R2-7 | F8 mechanism and timing relative to the plan commit documented in `revision_R2.md` (incl. pilot/main sample overlap) | post-hoc (review R2) | Reporting only |

## RQ2/RQ3 (fault injection): post-hoc (review R3)

Recorded 2026-12-12 KST. Run on the frozen main-grid outputs; reported in `inject\results\revision_R3.md` (output `inject\results\r3\r3.json`; code `inject\code\r3_analyses.py`). None changes the pre-specified mutants, grid, checks, thresholds or primary results.

| ID | Change | Label | Effect on primary results |
|---|---|---|---|
| R3-1 | Detection split into implementation faults (F1, F2, F4b, F5, F6, F7, F8) vs intent-dependent configurations (F3, F4a, F9), F4ab separate; reviewer counts checked | post-hoc (review R3) | Reporting only |
| R3-2 | Definition of output_changed documented from code (exact JSON equality of `reported`, no tolerance), with per-pipeline differing fields; F8 flag rests on the file path | post-hoc (review R3) | Reporting only |
| R3-3 | F7 rank-change mechanism verified (3-decimal rounding, ties, alphabetical tie-break) | post-hoc (review R3) | Reporting only |
| R3-4 | F6 formulas confirmed from code and stored counts; exact-zero p-values counted per corpus and B | post-hoc (review R3) | Reporting only |

## RQ1 (repository mining): post-hoc (review R2)

Recorded 2026-12-12 13:38 KST. IDs use the prefix R2-M (mining) to avoid clashing with the R2 rows of the injection experiment above. These analyses were run after R1 on the frozen main data (N = 3,130 unique notebooks) and are reported in `mine\results\revision_R2.md` / `revision_R2.json`. Code: `mine\code\revision_r2.py`. A private per-notebook feature file is at `mine\data\main\r2_features.jsonl`. Detectors, sample and labels are unchanged; re-detection reproduced the stored flags for 3,130/3,130 notebooks.

| # | Analysis | Label | Effect |
|---|---|---|---|
| R2-M1 | Detector eligibility denominators (exploratory). Applicability rules per detector computed from the AST, written after the main results. Reports eligible n, flagged among eligible, and Wilson CI; flags where a denominator is not reliable (D1 partly, D2/D4/D6 approximate, D5 not reliable). | post-hoc (review R2), exploratory | Exploratory only |
| R2-M2 | Precision sampling unit: instances per flagged notebook (D2, D3, D5, D10), and the inverse-inclusion-probability (exact hypergeometric, Hajek) weighted notebook-level precision for rater 1, rater 2 and the two-rater bounds. MC interval with Kish effective counts (100,000 draws, seed 2026). | post-hoc (review R2) | Sensitivity only |
| R2-M3 | Download identifier check: `collect.py` read, plus a re-hash of all 3,696 stored files against their blob SHA | post-hoc (review R2) | Reporting only (wording) |
| R2-M4 | Of the 105 notebooks with Hangul text data, those that also use a sentence-embedding library (D9 eligibility) | post-hoc (review R2) | Reporting only |

## RQ1 (repository mining): post-hoc (review R3)

Recorded 2026-12-12 14:10 KST. These are checks on frozen data, reported in `mine\results\revision_R3.md` / `revision_R3.json`. Code: `mine\code\revision_r3.py`. Nothing in the detectors, sample or labels changed.

| # | Check | Label | Effect |
|---|---|---|---|
| R3-M1 | Search completeness: page-1 `total_count` per query and size range from `data\search_log.jsonl`. Reports truncation (>1,000) and reported vs retrievable vs retrieved totals. | post-hoc (review R3) | Reporting only |
| R3-M2 | Labelling instructions documented. `results\labeling_instructions_rater1.md` quotes verbatim the instructions in effect; there was no separate prompt file, and rater 1 was not blind. `results\labeling_instructions_rater2.md` holds rater 2's instruction text (OpenAI GPT-6.2 Sol, agent runtime, 12 Dec 2026, no temperature control). | post-hoc (review R3) | Documentation only |
| R3-M3 | Cross-repository code-cell reuse (38.8%) recomputed from `summary.json`; definition and CI source stated | post-hoc (review R3) | Reporting only |
