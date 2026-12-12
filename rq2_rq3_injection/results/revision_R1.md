# Revision R1: post-hoc analyses for RQ2/RQ3 (fault injection)

All analyses here are **post-hoc (review R1)**, run on 2026-12-12 after the main analysis, on the frozen main-grid outputs (`results/main/runs`, 306 runs, n = 5,000 documents per corpus). They are logged in `docs/deviations.md` (section "RQ2/RQ3 (fault injection): post-hoc (review R1)"). None changes the pre-specified primary results. Rounding: every number is rounded once, half-up, from the shortest decimal representation of the stored value. Code: `code/r1_analyses.py`, `r1_lint.py`, `r1_run_tests.py`, `tests/test_reference.py`, `r1_sp_variants.py`, `r1_rounding.py`, `r1_report.py` (this file). Machine-readable output: `revision_R1.json`, `revision_R1.csv` (long format), `experiment_manifest.csv` and `results/r1/*`.

## 1. Experiment manifest

`results/experiment_manifest.csv` has one row per run (306 rows) with run_id, fault_id, mutant_id, corpus, model, seed, parameter, reference_id, execution_status, output_changed, invariant_detected_primary and invariant_detected_sensitive (plus script, checks_run, seconds). "Sensitive" uses the pre-specified more sensitive thresholds (I3 10%, I4 40%); all other checks are unchanged.

**9 error types (F1–F9) → 14 mutant scripts → 219 mutant runs.** F1 has two mutant scripts (F1g for LDA, F1b for BERTopic), F3 three (no_above 0.05, 0.1, 0.2) and F4 three (F4a, F4b, F4ab); the other six types have one each (1×2 + 1×3 + 1×3 + 6×1 = 14). With 7 reference scripts run on the same configurations (87 reference runs), the grid has 306 runs.

| Pipeline (script) | Design | Reference runs | Mutant runs | Total | Mutant runs by id |
|---|---|---:|---:|---:|---|
| `bertopic_topics` | 2 corpora (20NG, NSMC) x 3 seeds x 3 variants (REF, F1b, F9) | 6 | 12 | 18 | F1b 6; F9 6 |
| `lda_topics` | 3 corpora x 2 k (10, 20) x 5 seeds x 6 variants (REF, F1g, F7, F3 x 3) | 30 | 150 | 180 | F1g 30; F3_005 30; F3_010 30; F3_020 30; F7 30 |
| `term_share` | 3 corpora x 4 m (100, 300, 1000, 5000) x 2 variants (REF, F2) | 12 | 12 | 24 | F2 12 |
| `term_count` | 3 corpora x 2 variants (REF, F5); deterministic, no seed | 3 | 3 | 6 | F5 3 |
| `lexicon_sentiment` | 3 corpus/lexicon pairs (NSMC/KNU, IMDB/VADER, IMDB/Hu-Liu) x 4 variants (REF, F4a, F4b, F4ab); deterministic | 3 | 9 | 12 | F4a 3; F4ab 3; F4b 3 |
| `perm_test` | 3 corpora x 2 n_perm (100, 1000) x 5 seeds x 2 variants (REF, F6) | 30 | 30 | 60 | F6 30 |
| `figure` | 3 corpora x 2 variants (REF, F8); deterministic | 3 | 3 | 6 | F8 3 |
| **Total** |  | 87 | 219 | 306 |  |

- **BERTopic runs (18)** = 2 corpora (20NG, NSMC; IMDB was not run with BERTopic) × 3 seeds × 3 variants (REF, F1b, F9) = 6 reference + 12 mutant runs. BERTopic used 3 seeds, LDA 5 (pre-specified, run time).
- **F1 runs (36)** = F1g 30 (3 corpora × 2 k × 5 seeds) + F1b 6 (2 corpora × 3 seeds).
- Execution status: 302 runs have a job-log record with return code 0; 4 runs have their output file but lost their job-log record in the concurrent-append race (deviation D8): `lda_topics/F3_005__corpusnsmc_k10_seed5`, `perm_test/F6__corpus20ng_n_perm100_seed4`, `perm_test/F6__corpusimdb_n_perm100_seed1`, `perm_test/REF__corpusnsmc_n_perm1000_seed4`. The output file is written as the last step of each script, so these runs completed. No run failed.
- Output unchanged vs its reference: 4 of 219 mutant runs (`bertopic_topics/F9__corpus20ng_seed1`, `bertopic_topics/F9__corpus20ng_seed2`, `bertopic_topics/F9__corpus20ng_seed3`, `term_share/F2__corpusnsmc_m5000`): F9 on English 20NG (the English model is the correct one there) and F2 with m = 5,000 on NSMC (vocabulary smaller than m).

## 2. F4 lexicon sentiment, re-analysed

What the code does (read from `code/ref/lexicon_sentiment.py` and `code/common.py`):

- **Score 0** is classified **negative**: `pred = (score > 0)`; there is no neutral class. Documents whose matched tokens average exactly 0 therefore count as negative predictions. Reference runs contain such covered documents: IMDB/huliu 324; IMDB/vader 3; NSMC/knu 257 (of 5,000).
- **VADER is used as a lexicon only**: `common.load_lexicon('vader')` reads token → mean valence from `vader_lexicon.txt`; the document score is the mean valence of the matched content tokens (NN/JJ/VB/RB tags). `SentimentIntensityAnalyzer`, the compound score and VADER's negation, booster, capitalisation and punctuation rules are **not** used. Hu & Liu is a ±1 lexicon used the same way; KNU (NSMC) is looked up on Kiwi morphemes (VV/VA → form + "다").
- Unmatched documents: reference = missing (NaN, excluded from accuracy and d); F4b = 0 (hence predicted negative).

Definitions (all over the same 5,000 documents, gold labels balanced): (a) coverage = share of documents with ≥ 1 lexicon match; (b) conditional accuracy = accuracy over the documents the pipeline scored (the value the pipeline reports); (c) common-support accuracy = accuracy on documents with ≥ 1 match under both reference and variant; (d) correct-and-covered = share of **all** documents that have ≥ 1 match and are classified correctly; (e) Cohen's d (positive vs negative gold) on the common support. CIs: paired bootstrap over document IDs (1,000 resamples, seed 2026; same resample for reference and variant), percentile 95% CI of variant − reference. For F4ab a second common support is shown: documents with a score (non-missing) under both, which equals the reference-covered set because F4ab scores every document.

| Corpus / lexicon | Variant | (a) Coverage ref → var | (b) Cond. acc. Δ [95% CI] | (c) Common-support acc. Δ [95% CI] (n) | (d) Correct-and-covered Δ [95% CI] | (e) d on common support ref → var, Δ [95% CI] |
|---|---|---|---|---|---|---|
| IMDB / huliu | F4a | 0.999 → 0.929 | -0.132 [-0.147, -0.117] | -0.131 [-0.146, -0.117] (4,646) | -0.175 [-0.189, -0.161] | 1.24 → 0.55, -0.70 [-0.76, -0.64] |
| IMDB / huliu | F4b | 0.999 → 0.999 | 0.000 [-0.001, 0.000] | 0.000 [0.000, 0.000] (4,996) | 0.000 [0.000, 0.000] | 1.24 → 1.24, 0.00 [0.00, 0.00] |
| IMDB / huliu | F4ab | 0.999 → 0.929 | -0.148 [-0.163, -0.134] | -0.131 [-0.146, -0.117] (4,646) | -0.175 [-0.189, -0.161] | 1.24 → 0.55, -0.70 [-0.76, -0.64] |
| IMDB / huliu | F4ab, scored-by-both support | | | -0.148 [-0.162, -0.133] (4,996) | | 1.24 → 0.54, -0.70 [-0.76, -0.64] |
| IMDB / vader | F4a | 1.000 → 0.954 | -0.098 [-0.113, -0.085] | -0.098 [-0.112, -0.085] (4,771) | -0.125 [-0.139, -0.112] | 1.12 → 0.36, -0.75 [-0.81, -0.70] |
| IMDB / vader | F4b | 1.000 → 1.000 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] (4,999) | 0.000 [0.000, 0.000] | 1.13 → 1.13, 0.00 [0.00, 0.00] |
| IMDB / vader | F4ab | 1.000 → 0.954 | -0.103 [-0.117, -0.089] | -0.098 [-0.112, -0.085] (4,771) | -0.125 [-0.139, -0.112] | 1.12 → 0.36, -0.75 [-0.81, -0.70] |
| IMDB / vader | F4ab, scored-by-both support | | | -0.103 [-0.117, -0.089] (4,999) | | 1.13 → 0.36, -0.77 [-0.83, -0.72] |
| NSMC / knu | F4a | 0.657 → 0.306 | -0.041 [-0.061, -0.020] | -0.038 [-0.054, -0.021] (1,531) | -0.259 [-0.272, -0.246] | 0.94 → 0.74, -0.20 [-0.27, -0.14] |
| NSMC / knu | F4b | 0.657 → 0.657 | -0.067 [-0.077, -0.057] | 0.000 [0.000, 0.000] (3,285) | 0.000 [0.000, 0.000] | 0.96 → 0.96, 0.00 [0.00, 0.00] |
| NSMC / knu | F4ab | 0.657 → 0.306 | -0.148 [-0.166, -0.131] | -0.038 [-0.054, -0.021] (1,531) | -0.259 [-0.272, -0.246] | 0.94 → 0.74, -0.20 [-0.27, -0.14] |
| NSMC / knu | F4ab, scored-by-both support | | | -0.123 [-0.143, -0.106] (3,285) | | 0.96 → 0.49, -0.46 [-0.53, -0.39] |

Reference values (for reading the table): conditional accuracy IMDB/huliu 0.745; IMDB/vader 0.681; NSMC/knu 0.702; correct-and-covered IMDB/huliu 0.744; IMDB/vader 0.680; NSMC/knu 0.461.

Reading: the accuracy drop of F4a is not only a selection effect. On documents scored by both pipelines, NSMC accuracy still falls by -0.038 [-0.054, -0.021] (IMDB: huliu -0.131, vader -0.098), and the share of all documents that are covered and correct falls by 0.259 on NSMC (coverage 0.657 → 0.306). F4b leaves every common-support quantity unchanged by construction; its effect is confined to the conditional accuracy, through the unmatched documents now predicted negative (NSMC -0.067 [-0.077, -0.057]; IMDB huliu -0.0004, vader -0.0001, because only 4 (huliu) and 1 (vader) IMDB documents are unmatched).

## 3. Reference pipeline validation (unit tests)

`code/tests/test_reference.py`: 12 tests (11 functions, one parametrised over two corpora) on hand-computable synthetic inputs. All invariant-check functions (I1–I9) are replaced by stubs before each script runs and no test reads a check result. Command: `python -m pytest tests -q -rf -p no:cacheprovider -W ignore::RuntimeWarning` (pytest 9.2.0, Python 3.11.9).

| Step | Test(s) | Hand-computed expectation |
|---|---|---|
| Topic id ↔ keywords (LDA) | `test_lda_topic_table_maps_ids_to_own_keywords` | fake model with known topics; row t shows topic t's words; 10 documents each; mean gold label 1.0 / 0.0 |
| Weights equal model API (LDA) | `test_lda_weights_equal_model_api` | reported weights and keywords equal `show_topic()` of a real gensim model, value for value |
| df filter (LDA) | `test_lda_df_filter_keeps_words_at_half_of_documents` | words in 10 of 20 documents are kept at no_above 0.5 (vocabulary 6) |
| Term share over corpus total | `test_term_share_uses_corpus_total` | a: 3/5 = 0.6 with m = 1 (not 3/3); a, b, c = 0.6, 0.2, 0.2 with m = 3 |
| Token vs substring count | `test_term_count_counts_tokens_not_substrings` | cat = 2, category = 2 (substring counting gives cat = 4) |
| Lexicon scoring, unmatched → missing | `test_lexicon_scoring_unmatched_is_missing`, `test_lexicon_korean_dictionary_forms` | scores 2, −0.5, missing, 0, missing; n_scored 3; accuracy 1.0; score 0 → negative; Korean VA 좋 → 좋다 |
| Permutation p with +1 | `test_perm_p_two_docs_is_one`, `test_perm_p_floor_and_value` | 2 documents: p = 100/100 = 1; p = (exceed + 1)/(n_perm + 1) ≥ 1/2001; 4 documents: p ≈ 1/3 (within 0.05) |
| Figure non-blank | `test_figure_png_not_blank` | > 1% non-white pixels in the saved PNG (own pixel count, not I8) |
| Embedding model choice + BERTopic mapping | `test_bertopic_embedding_model_and_mapping` ×2 | NSMC → paraphrase-multilingual-MiniLM-L12-v2 with language 'multilingual'; 20NG → all-MiniLM-L6-v2 with 'english'; row t shows `get_topic(t)` |

**Result on the reference scripts: 12 passed in 3.27s** (exit code 0).

Exploratory: the same tests run with each mutant script in place of its reference (`K14_SCRIPT_OVERRIDE`). Every mutant fails at least one test:

| Mutant | Result | Failing tests |
|---|---|---|
| F1g | 2 failed, 10 passed in 3.44s | test_lda_topic_table_maps_ids_to_own_keywords, test_lda_weights_equal_model_api |
| F1b | 2 failed, 10 passed in 3.81s | test_bertopic_embedding_model_and_mapping[nsmc], test_bertopic_embedding_model_and_mapping[20ng] |
| F2 | 1 failed, 11 passed in 3.67s | test_term_share_uses_corpus_total |
| F3_005 | 3 failed, 9 passed in 3.31s | test_lda_topic_table_maps_ids_to_own_keywords, test_lda_weights_equal_model_api, test_lda_df_filter_keeps_words_at_half_of_documents |
| F3_010 | 3 failed, 9 passed in 3.39s | test_lda_topic_table_maps_ids_to_own_keywords, test_lda_weights_equal_model_api, test_lda_df_filter_keeps_words_at_half_of_documents |
| F3_020 | 3 failed, 9 passed in 3.41s | test_lda_topic_table_maps_ids_to_own_keywords, test_lda_weights_equal_model_api, test_lda_df_filter_keeps_words_at_half_of_documents |
| F4a | 2 failed, 10 passed in 3.32s | test_lexicon_scoring_unmatched_is_missing, test_lexicon_korean_dictionary_forms |
| F4b | 1 failed, 11 passed in 3.47s | test_lexicon_scoring_unmatched_is_missing |
| F4ab | 2 failed, 10 passed in 3.39s | test_lexicon_scoring_unmatched_is_missing, test_lexicon_korean_dictionary_forms |
| F5 | 1 failed, 11 passed in 3.37s | test_term_count_counts_tokens_not_substrings |
| F6 | 1 failed, 11 passed in 3.34s | test_perm_p_floor_and_value |
| F7 | 3 failed, 9 passed in 3.30s | test_lda_topic_table_maps_ids_to_own_keywords, test_lda_weights_equal_model_api, test_lda_df_filter_keeps_words_at_half_of_documents |
| F8 | 1 failed, 11 passed in 3.48s | test_figure_png_not_blank |
| F9 | 1 failed, 11 passed in 3.49s | test_bertopic_embedding_model_and_mapping[nsmc] |

Caveats: on the tiny synthetic corpus the F3 filters remove every word, so F3 fails by an exception (not silently as in the real corpora). F7 fails the weights test by value (rounded weights); its failures on the two fake-model LDA tests come from the fake model having no `print_topics()`.

## 4. Linter fairness: full message-set diff

Versions: pylint 4.2.0 (astroid 4.4.1), ruff 0.17.7; Python 3.11.9. Configuration: pylint default (no pylintrc/pyproject/setup.cfg/tox.ini in the code folder or its parents: none); ruff `--isolated` (no config files), default rules and `--select ALL`. Environment: PYTHONPATH = code folder, PYLINTHOME = `data/cache/pylint`, cwd = code folder. Exact commands and exit codes: `results/r1/lint_commands.txt`; all messages: `results/r1/lint_full_diff.json`.

Commands (per file): `pylint --output-format=json <file>`; `ruff check --isolated --no-cache --output-format=json <file>`; `ruff check --isolated --no-cache --output-format=json --select ALL <file>`.

Method: all messages of the mutant script were matched to the reference script's messages as a multiset on (reference-aligned line, code, message text with file names removed); the line alignment uses difflib so that a moved line does not create a spurious difference. A new message is classed **related** to the fault only if it is on a mutated line and is not a pure layout code.

| Mutant | pylint: ref / mut / new | ruff default: ref / mut / new | ruff ALL: ref / mut / new | New messages (class) | Disappeared |
|---|---|---|---|---|---|
| F1g | 2 / 2 / 0 | 0 / 0 / 0 | 4 / 4 / 0 | none | 0 |
| F1b | 2 / 2 / 0 | 0 / 0 / 0 | 7 / 7 / 0 | none | 0 |
| F2 | 2 / 2 / 0 | 0 / 0 / 0 | 3 / 3 / 0 | none | 0 |
| F3_005 | 2 / 2 / 0 | 0 / 0 / 0 | 4 / 4 / 0 | none | 0 |
| F3_010 | 2 / 2 / 0 | 0 / 0 / 0 | 4 / 4 / 0 | none | 0 |
| F3_020 | 2 / 2 / 0 | 0 / 0 / 0 | 4 / 4 / 0 | none | 0 |
| F4a | 2 / 2 / 0 | 0 / 0 / 0 | 3 / 2 / 0 | none | 1 |
| F4b | 2 / 2 / 0 | 0 / 0 / 0 | 3 / 3 / 0 | none | 0 |
| F4ab | 2 / 2 / 0 | 0 / 0 / 0 | 3 / 2 / 0 | none | 1 |
| F5 | 2 / 2 / 0 | 0 / 0 / 0 | 3 / 3 / 0 | none | 0 |
| F6 | 3 / 3 / 0 | 0 / 0 / 0 | 6 / 6 / 0 | none | 0 |
| F7 | 2 / 3 / 1 | 0 / 0 / 0 | 4 / 4 / 1 | pylint: C0301@52 (unrelated (layout/style)); ruff_all: E501@52 (unrelated (layout/style)) | 1 |
| F8 | 4 / 4 / 0 | 0 / 0 / 0 | 3 / 3 / 0 | none | 0 |
| F9 | 2 / 2 / 0 | 0 / 0 / 0 | 7 / 6 / 0 | none | 1 |

Fault-related new messages over all 14 mutants and 3 tool settings: **0**. The only new messages are line-length messages on F7's mutated line (pylint C0301, ruff E501 under ALL). Disappeared messages (F4a, F4ab, F9 under ruff ALL) are E501 line-too-long messages on the reference's own long line that the mutation shortened. Exit codes do not separate reference from mutant: pylint returns 16 (convention messages only) and ruff ALL returns 1 for every reference and mutant script; ruff default returns 0 for all.

**Positive control** (`results/r1/positive_control/pc_term_count.py`: the reference `term_count.py` plus `import os` (unused) and `print(undefined_total)`):

| Tool | Exit ref → control | New messages | Unused import found | Undefined name found |
|---|---|---|---|---|
| pylint | 16 → 22 | E0602@32, W0611@6 | yes | yes |
| ruff_default | 0 → 1 | I001@2, F401@6, F821@32 | yes | yes |
| ruff_all | 1 → 1 | I001@2, F401@6, T201@32, F821@32 | yes | yes |

All three settings run and report both injected defects (pylint W0611 + E0602, exit 16 → 22; ruff F401 + F821), so the silence on the 14 mutants is not a tool failure.

## 5. Invariant checks

**False alarms:** 0/87 reference runs at the primary thresholds and 0/87 at the sensitive thresholds; Wilson 95% CI [0, 0.042] (upper bound 4.2%). Per-script reference counts are small (e.g. 3 lexicon or 3 figure references), so per-check false-alarm rates are not estimated precisely.

**Run level** (219 mutant runs; 215 whose output differs from the reference):

| Thresholds | All mutant runs | Output-changed runs |
|---|---|---|
| primary | 146/219 = 66.7% [60.2, 72.6] | 146/215 = 67.9% [61.4, 73.8] |
| sensitive | 168/219 = 76.7% [70.7, 81.8] | 168/215 = 78.1% [72.1, 83.1] |

The run-level rate is dominated by how many runs each fault has in the grid (F3 90 runs, F4 9), so the fault-type view below is the more informative summary.

**Fault-type level** (9 types):

| Type | Runs | Output changed | Detected, primary | Detected, sensitive | Primary on changed runs |
|---|---:|---:|---:|---:|---:|
| F1 | 36 | 36 | 36/36 | 36/36 | 36/36 |
| F2 | 12 | 11 | 11/12 | 11/12 | 11/11 |
| F3 | 90 | 90 | 30/90 | 50/90 | 30/90 |
| F4 | 9 | 9 | 0/9 | 2/9 | 0/9 |
| F5 | 3 | 3 | 3/3 | 3/3 | 3/3 |
| F6 | 30 | 30 | 30/30 | 30/30 | 30/30 |
| F7 | 30 | 30 | 30/30 | 30/30 | 30/30 |
| F8 | 3 | 3 | 3/3 | 3/3 | 3/3 |
| F9 | 6 | 3 | 3/6 | 3/6 | 3/3 |

- primary: types with ≥ 1 run detected 8/9; types with every output-changed run detected 7/9; types with every run detected 5/9.
- sensitive: types with ≥ 1 run detected 9/9; types with every output-changed run detected 7/9; types with every run detected 5/9.

**What each check inspects** (verified in `code/checks.py` and the call sites in `code/ref/`; no check reads source code):

| Check | Inspects | Rule | Class |
|---|---|---|---|
| I1 | displayed topic rows vs the fitted model's own keyword API for the same id (`show_topic` / `get_topic`) | any row differs | semantic consistency (output vs model) |
| I2 | reported share denominator vs an independent recount of all tokens | ratio ≠ 1 | semantic consistency (independent recount) |
| I3 | share of the 100 most frequent terms missing from the kept vocabulary | > 20% (10%, 30%) | threshold heuristic |
| I4 | share of documents with ≥ 1 lexicon match (from match counts, not scores) | < 30% (20%, 40%) | threshold heuristic |
| I5 | reported term counts vs token-boundary recount, aggregated | ratio > 1.05 | semantic consistency with a tolerance |
| I6 | reported p-values vs the floor 1/(n_perm + 1) | any p below the floor | mathematical invariant (semantic consistency) |
| I7 | the reported weight **values**: all multiples of 0.001, or tied weights within a topic | either holds | output-signature heuristic; it does **not** inspect whether `print_topics` is used |
| I8 | grey-level standard deviation of the saved PNG | < 1.0 | artefact sanity check (fixed threshold) |
| I9 | share of documents containing Hangul and the configured embedding-model name | > 50% Hangul and model not in the multilingual list | configuration check |

Summary of the classes: semantic consistency / invariants I1, I2, I5, I6; threshold or signature heuristics I3, I4, I7, I8; configuration check I9.

**Post-hoc exploratory checks I4a / I4b** (label: post-hoc (review R1), exploratory; not part of the primary results or Fig. 5):

- I4a: matched-token ratio = lexicon matches found by the pipeline / lexicon matches when every token of the document (any part of speech) is looked up with the same key rules; flag if < 0.8 (threshold chosen post hoc, tunable). Also shown: noun share of the pipeline's matched tokens. The recount of the pipeline's matches equals the run's own `n_matched` in all 12 runs.
- I4b: unmatched documents must be missing: flag if any document with 0 matches has a numeric score. This check reads the representation that F4b changes, so its detection is close to true by construction.

| Corpus / lexicon | Run | I4a ratio | I4a flag | Noun share of matches | Unmatched docs | Unmatched with a numeric score | I4b flag | I4 (primary) |
|---|---|---:|---|---:|---:|---:|---|---|
| IMDB / huliu | F4a | 0.274 | flag | 1.000 | 354 | 0 | – | – |
| IMDB / huliu | F4ab | 0.274 | flag | 1.000 | 354 | 354 | flag | – |
| IMDB / huliu | F4b | 0.957 | – | 0.286 | 4 | 4 | flag | – |
| IMDB / huliu | REF | 0.957 | – | 0.286 | 4 | 0 | – | – |
| IMDB / vader | F4a | 0.293 | flag | 1.000 | 229 | 0 | – | – |
| IMDB / vader | F4ab | 0.293 | flag | 1.000 | 229 | 229 | flag | – |
| IMDB / vader | F4b | 0.936 | – | 0.313 | 1 | 1 | flag | – |
| IMDB / vader | REF | 0.936 | – | 0.313 | 1 | 0 | – | – |
| NSMC / knu | F4a | 0.293 | flag | 1.000 | 3,469 | 0 | – | – |
| NSMC / knu | F4ab | 0.293 | flag | 1.000 | 3,469 | 3,469 | flag | – |
| NSMC / knu | F4b | 0.915 | – | 0.321 | 1,715 | 1,715 | flag | – |
| NSMC / knu | REF | 0.915 | – | 0.321 | 1,715 | 0 | – | – |

Detection: I4a flags F4a 3/3 and F4ab 3/3, not F4b (0/3, as expected); I4b flags F4b 3/3 and F4ab 3/3. Combined (I4a or I4b): 9/9 F4 runs. False alarms on the 3 lexicon references: I4a 0/3, I4b 0/3. Reference I4a ratios are 0.957, 0.936, 0.915 against 0.274, 0.293, 0.293 for F4a, so the 0.8 threshold is not critical here, but it was set after seeing the data and has only 3 reference runs behind it. These checks apply only to the 12 lexicon runs, so the primary 0/87 false-alarm count and the primary detection results are unchanged.

## 6. Semantic-preserving mutant variants (exploratory)

Two new code expressions of the same fault for F1 (LDA), F2 and F5, written to `code/mutants_sp/` and run once on 20NG (n = 5,000; seed 1, k = 10 for LDA; m = 100 for F2) with the invariant checks inside the script as in the main grid. Outputs: `results/r1/sp_runs/`, `results/r1/sp_variants.json`.

| Variant | Code change | Output changed vs reference | Identical to the original mutant | Target check (value) | Any check flags |
|---|---|---|---|---|---|
| F1_v1_modulo | topic words looked up at (id + 1) mod k | yes | no | I1 flag (1.000) | yes |
| F1_v2_sorted_position | rows sorted by topic size, keywords taken by row position | yes | no | I1 flag (0.900) | yes |
| F2_v1_invocab_loop | denominator = in-vocabulary tokens counted per document | yes | yes | I2 flag (0.142) | yes |
| F2_v2_l1_normalize | shares from l1-normalised truncated counts (no explicit denominator) | yes | yes | I2 flag (0.142) | yes |
| F5_v1_split | substring count via str.split | yes | yes | I5 flag (1.625) | yes |
| F5_v2_joined_text | substring count on the whole corpus joined into one string | yes | yes | I5 flag (1.625) | yes |

Detected: 6/6. I1 value = share of topic rows whose keywords differ from the model's (F1_v1 10/10 rows, F1_v2 9/10). The F2 and F5 variants reproduce the original mutant's output exactly (F2 inflation 7.06, F5 overcount 1.62). Caveat: F2_v2 has no denominator variable, so the denominator passed to I2 is the one implied by the reported table (count / share). The checks compare outputs with an independent recount or the model API, so they do not depend on how the faulty line is written; this is a small exploratory check (6 variants, one configuration), not a robustness estimate.

## 7. Rounding check (half-up)

All quoted values re-derived from the stored raw values with one half-up rounding (`results/r1/rounding_check.csv`, 86 rows). Values that change:

| Quantity | Raw | Previously quoted | Correct (half-up) | Where |
|---|---|---|---|---|
| F5 aggregate overcount 20NG | 1.624563021946009 | 1.63 | 1.62 | RQ2 text / tables |
| F7 rank positions changed, English min | 0.385 | 38% | 39% | RQ2 text |
| F3 top-10 words removed, no_above 0.05, k=10, 20ng | 0.3625 | 36.2% | 36.3% | Fig.3 caption (new Fig.4) |
| Wilson 95% upper bound, 0/87 false alarms | 0.04228750758302656 | 0.04 | 0.042 | RQ3 text / Fig.5 caption |
| RQ1 D5 precision-adjusted share | 0.03554313099041534 | 2.8% | 3.6% | Fig.5 caption (new Fig.2) |

Checked and unchanged: F5 aggregate overcount IMDB 1.49; F5 aggregate overcount NSMC 1.08; F7 rank positions changed, English max 58%; F7 rank positions changed, NSMC min 5%; F7 rank positions changed, NSMC max 8%; F3 top-10 words removed, no_above 0.05, k=10, imdb 60.6%; F3 top-10 words removed, no_above 0.05, k=10, nsmc 1.1%; F2 inflation m=100 20ng 7.06; F2 inflation m=100 20ng CI low 6.74; F2 inflation m=100 20ng CI high 7.43; F2 inflation m=100 imdb 4.41; F2 inflation m=100 imdb CI low 4.36; F2 inflation m=100 imdb CI high 4.46; F2 inflation m=100 nsmc 2.30; F2 inflation m=100 nsmc CI low 2.26; F2 inflation m=100 nsmc CI high 2.35; F2 inflation m=5000 English min 1.23; F2 inflation m=5000 English max 1.34; F1 LDA share error min 0.037; F1 LDA share error max 0.140; F1 BERTopic share error min 0.005; F1 BERTopic share error max 0.006; F6 share of p = 0, min 35%; F6 share of p = 0, max 60%; F3 NSMC matched Jaccard k=10 0.15; F3 NSMC noise floor median k=10 0.16; F3 NSMC matched Jaccard k=20 0.11; F3 NSMC noise floor median k=20 0.13; F9 NSMC NPMI faulty, max -0.33; F9 NSMC NPMI faulty, min -0.34; F9 NSMC NPMI reference, max -0.27; F9 NSMC NPMI reference, min -0.29; RQ1 D5 share flagged (178/3130) 5.7%; RQ1 D10 share flagged (130/3130) 4.2%; RQ1 D3 share flagged (88/3130) 2.8%.

Note on the RQ1 D5 row: the earlier Fig. 5 caption quoted 2.8% (share × instance-level precision 15/30, = 2.8%). The RQ1 revision (mine `revision_R1.md`, item R1-3) redefined the adjusted share at the notebook level (15/24), which gives 3.6% [MC 95% CI 2.4, 4.7] with rater 1's labels. The new Fig. 2 and its caption show the two-rater range instead (mine `rater_range_R1.json`; see figure_notes.md).

## 8. Figures re-exported in citation order

`S14_Figure/make_figures.py --v2` writes `S14_Figure/figures_v2/` (PNG 600 dpi + PDF). Mapping old → new: Fig1 → Fig.1 (overview), Fig5 → Fig.2 (RQ1 prevalence), Fig2 → Fig.3 (F2), Fig3 → Fig.4 (F3), Fig4 → Fig.5 (detection). Content changes: the RQ1 figure (new Fig. 2) shows the flagged share (Wilson 95% CI) and the notebook-level precision-adjusted share as a two-rater range (lower = TP by both raters, upper = TP by either; Monte Carlo 95% intervals; from mine `rater_range_R1.json`, post-hoc review R1). The detection figure (new Fig. 5) keeps the primary pre-specified results only; the Wilson upper bound for 0/87 and the post-hoc I4a/I4b are reported in the caption/text, not in the figure. `figures/` (v1) is left unchanged.

