# Revision R2: post-hoc analyses for RQ2/RQ3 (fault injection)

All items are **post-hoc (review R2)**, run 2026-12-12 on the frozen main-grid outputs and logged in `docs/deviations.md`. Rounding: once, half-up. Code: `code/r2_analyses.py`, `r2_f1_outlier.py`, `r2_counterexamples.py`, `r2_rerun_lost.py`, `r2_report.py`. Outputs: `results/r2/*`.

## 1. Macro (equal-weighted) detection

Unit = fault type (9 types F1–F9): the detection rate is computed within each type over its runs, then averaged with equal weight per type. A second unit, the 14 mutant scripts (F1g, F1b, F3_005/010/020, F4a/b/ab, ...), is shown for comparison. Micro = pooled over runs.

| Thresholds | Runs | Micro (pooled runs) | Macro over 9 fault types | Macro over 14 mutants |
|---|---|---|---|---|
| primary | all mutant runs | 146/219 = 66.7% | 75.0% | 60.1% |
| primary | output-changed runs | 146/215 = 67.9% | 81.5% | 64.3% |
| sensitive | all mutant runs | 168/219 = 76.7% | 79.9% | 69.6% |
| sensitive | output-changed runs | 168/215 = 78.1% | 86.4% | 73.8% |

The reviewer's values 75.0 / 79.9 / 81.5 / 86.4 are **verified**: they are the macro rates over the 9 fault types (primary-all / sensitive-all / primary-changed / sensitive-changed). Per-type rates (primary, all runs): F1 100.0%, F2 91.7%, F3 33.3%, F4 0.0%, F5 100.0%, F6 100.0%, F7 100.0%, F8 100.0%, F9 50.0%.

## 2. F1 measurement

Code: `analyze.py::f1_metrics`; the mutated lines are `lda_topics.py` line 45 (`topic_words[tid - 1]`) and `bertopic_topics.py` line 49 (`get_topic(tid + 1)`).

- **Share error (per row).** Each displayed row keeps its own topic id t, its own document count and share (computed from documents assigned to t); only the keywords are shifted. For each row the true source topic s of the displayed keywords is found by matching them to the model's keyword list. Share error = mean over rows of |share(t) − share(s)|, i.e. the difference between the share printed next to the keywords and the share of the topic those keywords actually describe. Rows with empty keywords are skipped.
- **Most-negative-topic agreement** (NSMC, IMDB only; gold sentiment needed). For every real topic (id ≥ 0) the mean gold label of its documents is computed; the truly most negative topic is the minimum. The reader's choice is the displayed row with the lowest mean label (rows with id ≥ 0; the row's mean label is correct for its id). Agreement = 1 if that row's displayed keywords equal the true most-negative topic's keywords. Because only keywords are shifted, the chosen row is the right topic id with another topic's keywords, so agreement is 0 in every run (as the shift implies; observed 0 in all NSMC/IMDB F1 runs).
- **BERTopic, last topic id:** `get_topic(max_id + 1)` returns False, which the table code turns into an empty keyword list; the last row is shown with no keywords (silent, no error).
- **BERTopic outlier topic −1:** included in the table (it is in `get_topic_info()`), and under F1b it shows topic 0's keywords. It is **included** in the share error (its share is the outlier share) and **excluded** from the most-negative agreement (only ids ≥ 0).

Automatic row-mapping check over all 36 F1 runs (`results/r2/f1_mapping.csv`, one row per displayed topic row):

| Mutant | Runs | Rows | Keywords equal reference row (same id) | Document count equal reference row | True topic of displayed keywords | Model / assignments identical to reference |
|---|---:|---:|---:|---:|---|---|
| F1g (LDA) | 30 | 450 | 0 | 450 | id − 1 in 420 rows; row 0 shows the last topic (k − 1) in 30 rows (Python index −1 wraps) | 30/30 / 30/30 |
| F1b (BERTopic) | 6 | 348 | 0 | 348 | id + 1 in 342 rows (incl. the outlier row showing topic 0 in 6 runs); last topic row empty in 6 runs | 6/6 / 6/6 |

Every displayed row of every F1 run shows another topic's keywords (0 of 798 rows match the reference row), while ids, counts and shares are unchanged; the fitted model and document assignments are identical to the reference in all 36 runs, so the shift is the only difference.

Sensitivity of the BERTopic share error to the outlier row (median over 3 seeds; `results/r2/f1_share_error_outlier.json`): 20NG 0.0047 with the outlier row vs 0.0015 without; NSMC 0.0062 vs 0.0037. The outlier share is 20.8–49.4% of documents, so the outlier row dominates the reported BERTopic value (0.005–0.006). LDA has no outlier row (identical values).

## 3. Counterexamples for the output checks

Checks called directly from `code/checks.py` with synthetic inputs (`results/r2/counterexamples.json`). Legitimate case that fires = false alarm; faulty case that does not fire = miss.

| Case | Check | Kind | Situation | Value | Fires (primary) | Outcome |
|---|---|---|---|---:|---|---|
| C1 | I2 | legitimate | shares intentionally reported 'within the top-20 terms'; denominator = top-20 total, stated in the table note | 0.750 | yes | false alarm |
| C2 | I3 | legitimate | 25 of the 100 most frequent words removed on purpose as domain stop words (e.g. 'movie', 'film' in reviews) | 0.250 | yes (sensitivity: lo fires, hi no) | false alarm |
| C3 | I4 | legitimate | small domain lexicon (e.g. clinical terms): 25% of documents contain a term, which is correct for the domain | 0.250 | yes (sensitivity: lo no, hi fires) | false alarm |
| C4 | I5 | faulty | substring counting adds 3 hits to 100 true tokens (1.03x, below the 1.05 tolerance) | 1.030 | no | miss |
| C5 | I6 | faulty | p = exceed / n_perm (missing +1) with every exceed >= 1, so no p-value is 0 | 0.000 | no | miss |
| C6a | I7 | legitimate | full-precision weights that happen to be multiples of 0.001 (tiny vocabulary / exact fractions) | 0.000 | yes | false alarm |
| C6b | I7 | legitimate | two words with genuinely equal probability (identical counts in a small topic), full precision | 1.000 | yes | false alarm |
| C7a | I8 | legitimate | minimal sparkline: one thin light-grey line, no axes | 1.137 | no | correct (no flag) |
| C7b | I8 | legitimate | simple bar chart with axes (3 bars) | 61.693 | no | correct (no flag) |
| C8 | I9 | legitimate | Korean texts embedded with a multilingual model not on the allow-list (sentence-transformers/LaBSE) | 0.800 | yes | false alarm |

Summary: 6 false alarms and 2 misses in 10 cases; the I8 cases do not fire (the sparkline's grey-level SD 1.14 is just above the 1.0 threshold). The checks are tuned to the injected faults and need the analyst's context (a documented denominator, a deliberate stop list, a domain lexicon, a different multilingual model) to be read correctly.

What I5 and I6 inspect (from code): **I5** = sum of the reported counts of the reported terms / sum of their token-boundary counts in the token lists (one aggregate ratio over the top-50 terms; flag if > 1.05), so per-term overcounts can be hidden by the aggregate. **I6** = share of reported p-values below the floor 1/(n_perm + 1) (flag if any). Without the +1, p = exceed/n_perm is ≥ 1/n_perm > 1/(n_perm + 1) whenever exceed ≥ 1, so I6 only detects F6 when some term has exceed = 0 (p = 0); in the grid that happened in all 30 F6 runs.

## 4. Re-run of the 4 runs with lost job-log records

Identified from `experiment_manifest.csv` (execution_status "job-log record lost"). Re-run with the original command (thread variables = 1, as in the main run) into a new directory `results/r2/rerun/`; details in `results/r2/rerun_lost.json`.

| run_id | Return code | stderr | Wall (s) | Output sha256 (re-run, first 12) | Byte-identical | Identical except output path |
|---|---:|---|---:|---|---|---|
| `lda_topics/F3_005__corpusnsmc_k10_seed5` | 0 | empty | 2.8 | f384c5590dc4 | no | yes |
| `perm_test/F6__corpus20ng_n_perm100_seed4` | 0 | empty | 2.3 | 9e4a823125e4 | no | yes |
| `perm_test/F6__corpusimdb_n_perm100_seed1` | 0 | empty | 2.6 | 86af26613c1f | no | yes |
| `perm_test/REF__corpusnsmc_n_perm1000_seed4` | 0 | empty | 0.9 | 2fe9a9fe01d2 | no | yes |

The files differ byte-wise only because `config.out` stores the output path; with that field removed the content hashes are identical for all 4 runs (reported values, checks and diagnostics). The LDA run loaded the cached model fitted during the main grid (cache key = corpus, n, k, seed and dictionary), so this confirms the script and analysis are reproducible, not a fresh LDA fit.

## 5. Manifest and configuration checks

- **Same corpus sample.** Every script loads `data/samples/<corpus>_n5000.jsonl` via `common.load_sample`; all 306 runs have n = 5,000 in their config. Doc-id hashes (sha256 of the id sequence, first 16): 20NG abbecdc63bb5c00e (5,000 ids, 5,000 unique); NSMC 63e6e477c316c866 (5,000 ids, 5,000 unique); IMDB 9eaa4136843a052c (5,000 ids, 5,000 unique). Gold-label vectors are identical between each mutant and its reference in 171/171 runs that store them.
- **Run configs.** 219/219 mutant runs have a config identical to their reference (all arguments except the output path).
- **Script diffs.** 14/14 mutant scripts differ from their reference only on the manifest lines, with the same number of lines (F8 is a swap of lines 35–36). Full diffs: `results/r2/manifest_checks.json`.
- **F6 permutations.** Reference and F6 use the same seed and `np.random.default_rng(seed)` draw order: the exceedance counts are identical in 30/30 pairs (observed statistics 30/30, terms 30/30); only the p-value formula differs.
- **Permutation groups.** 20NG: comp.* newsgroups (group 1, 1,303 documents) vs all other newsgroups (3,697); NSMC 2,517/2,483 and IMDB 2,500/2,500 by gold sentiment. Statistic per term (20 terms with the highest document frequency): difference in mean per-document relative frequency between groups, two-sided (|permuted| ≥ |observed|).
- **Seeds and threads.** LDA: gensim `LdaModel` (single-core), random_state = seed (1–5), passes 10, iterations 100, chunksize 2000, symmetric alpha. BERTopic: UMAP random_state = seed (1–3; n_neighbors 15, 5 components, min_dist 0, cosine), HDBSCAN min_cluster_size 10 (eom), precomputed embeddings. Each job ran with OMP/MKL/OpenBLAS/NUMBA threads = 1, 12 parallel workers (main run log: `workers=12 threads=1`). LDA mutants with the reference dictionary (F1g, F7) load the cached reference model (keywords identical 30/30 and 30/30); BERTopic is refitted in every run, and the refits reproduce the reference keywords exactly (F1b 6/6, F9 on 20NG 3/3), so the BERTopic pipeline is deterministic at these settings.
- **Wall time 7.8 min.** The main log shows `ALL DONE 467s, 306 jobs run` for `run_grid.py` (START 11:08:04, END 11:17:15 including mutant generation, lint and analysis). The samples and all sentence embeddings (both models for 20NG/NSMC, including the English model on NSMC used by F9) were precomputed earlier by `prep_data.py --embed` (cache files 10:46:59–10:47:50; prep log 110.2 s 20NG, 50.6 s NSMC, 145.4 s IMDB) and are **not** in the 7.8 min. LDA fitting **is** included: the 100 n = 5,000 LDA cache files were written 11:09:47–11:16:12, during the grid.
- **F9 config diff (BERTopic).** One line: `EMBED_MODEL = {"en": "all-MiniLM-L6-v2", "ko": "paraphrase-multilingual-MiniLM-L12-v2"}[lang]` → `EMBED_MODEL = "all-MiniLM-L6-v2"` (line 30). Unchanged: `language` (still 'multilingual' for NSMC, 'english' for 20NG), UMAP, HDBSCAN, CountVectorizer, top_n_words and seed. So F9 changes only the embedding model; on 20NG the model is the same as the reference and the output is identical (3/3), on NSMC the keywords differ in 3/3 runs.


## F8 mechanism

`code/ref/figure.py` sets the backend explicitly with `matplotlib.use("module://matplotlib_inline.backend_inline")` (matplotlib 3.11.2, matplotlib-inline 0.2.2, IPython 9.19.1), i.e. the backend a Jupyter notebook uses; it is not Agg (deviation D2). The runner (`run_grid.py`) starts each script as a plain `python` subprocess (no IPython kernel; no MPLBACKEND set). In the F8 mutant the two lines are swapped, so `plt.show()` runs before `plt.savefig(png, dpi=100)`. The inline backend's `show()` passes each open figure to `IPython.display.display` (with no running shell this only prints the figure's text repr) and then, because `InlineBackend.close_figures` defaults to True, calls `matplotlib.pyplot.close("all")`. The bar chart is therefore closed before saving; `plt.savefig` acts on `plt.gcf()`, which creates a new empty figure with the default size, and writes it. Result: every F8 PNG is 640 × 480 px (default 6.4 × 4.8 in at 100 dpi) with a single grey level, I8 grey-level SD 0 (reference PNGs: 600 × 400 px, I8 SD 46.0–65.2); the script exits with code 0 and no message. This is the same backend and default (close_figures = True) that a Jupyter notebook uses, which is why D2 chose it; under the Agg backend `show()` does not close the figure and F8 would not produce a blank file.

## Timing relative to plan commit

All timestamps are local machine time, Korea Standard Time (UTC+9; Windows time zone "Korea Standard Time"): the run log uses PowerShell `Get-Date` (local), job records use `time.strftime` (local), and file modification times are shown in local time. The plan commit is `0da6383`, dated 2026-12-12 11:07:28 +0900 in the git log, so all times are on the same clock.

- Before the commit, main data were prepared but no outcome was computed on them: `prep_data.py --n 5000 --embed` wrote the n = 5,000 samples (10:45:30–10:50:14) and the sentence-embedding caches (10:46:59–10:47:50). This step samples, tokenizes and embeds only; it computes no topic model, share, count, sentiment, p-value, check or effect measure.
- First main-grid outcome: the main grid started 11:08:04 (run log START); the earliest main run output file is 11:09:51 (F3_005__corpus20ng_k10_seed2.json) and the n = 5,000 LDA models were fitted from 11:09:47. No main-run outcome exists before 11:07:28.
- Exception, by design: the pilot (n = 1,000) computed outcomes before the commit (pilot run outputs 10:42:44–10:44:31; first pilot analysis 11:05:34, deviation D5). The pilot samples are not disjoint from the main samples: pilot documents also in the main sample 983/1000 (20NG), 1000/1000 (NSMC), 1000/1000 (IMDB). Decisions taken from the pilot are logged as pre-commit deviations D1–D4.
