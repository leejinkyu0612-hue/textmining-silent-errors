# Revision R3: post-hoc checks (review R3)

Post-hoc (review R3). Computed on the frozen main-grid outputs (`results\experiment_manifest.csv`, `results\main\runs\`); code `code\r3_analyses.py`, output `results\r3\r3.json`. Detection = invariant check fires at the primary thresholds. Nothing in the pre-specified mutants, grid, checks, thresholds or primary results changes. Percentages rounded half-up.

## 1. Detection by fault class (primary thresholds)

| Group | Runs | Output changed | Detected | Detected / changed |
|---|---|---|---|---|
| Implementation faults: F1 (LDA 30, BERTopic 6), F2, F4b, F5, F6, F7, F8 | 117 | 116 | 113 | 113/116 (97.4%) |
| Intent-dependent configurations: F3 (3 levels), F4a, F9 | 99 | 96 | 33 | 33/96 (34.4%) |
| F4ab (both F4 changes combined; reported separately) | 3 | 3 | 0 | 0/3 |

Per mutant (runs / changed / detected): F1 LDA 30/30/30; F1 BERTopic 6/6/6; F2 12/11/11; F4b 3/3/0; F5 3/3/3; F6 30/30/30; F7 30/30/30; F8 3/3/3; F3 no_above 0.05 30/30/20, 0.10 30/30/10, 0.20 30/30/0; F4a 3/3/0; F9 6/3/3.

Reviewer's statement, checked:
- "All 113 output-changing runs of F1, F2, F5–F8 detected": **correct.** These faults have 114 runs; 113 change the output and all 113 are detected. The one unchanged run is F2 on NSMC with m = 5,000 (the vocabulary cap does not bind, so denominator and table are identical to the reference).
- "33 of 93 runs of F3 and F9": **correct only as "33 of 93 output-changing runs".** F3 + F9 have 96 runs (90 + 6), of which 93 change the output and 33 are detected (33/93 = 35.5%; 33/96 = 34.4%). The 3 unchanged runs are F9 on 20NG: the reference already uses the English model for English corpora, so the F9 mutant (English model for every corpus) is a no-op there; F9 on NSMC is 3/3 changed and 3/3 detected. Of the 33 detections, 20 are F3 at 0.05, 10 at 0.10, 0 at 0.20, and 3 are F9.
- "None of 9 F4 runs": **correct.** F4a 0/3, F4b 0/3, F4ab 0/3; all 9 change the output.
- Note for the requested split: because F4b (an implementation fault) is never detected, "all implementation faults detected" does not hold; it is 113 of 116 output-changing implementation runs, and the 3 misses are exactly the F4b runs.

## 2. Definition of `output_changed`

Code: `analyze.py`, line 334: `changed_vs_ref = not same_reported(ref, run)` for every non-reference run, where (lines 108–110)

```
def same_reported(a, b):
    return json.dumps(a["reported"], sort_keys=True) == json.dumps(b["reported"], sort_keys=True)
```

`ref` is the reference run with the same script and configuration (corpus, k, seed, m or B). The comparison is exact equality of the JSON serialisation of the whole `reported` dict (floats as Python shortest repr; keys sorted). There is **no tolerance**: any difference in any field, however small, counts as changed. Only `reported` is compared; checks, diagnostics and config are not. The manifest column `output_changed` is this flag.

Fields in `reported` per pipeline, and which ones actually differed:

| Script (faults) | `reported` fields | Fields that differ from the reference |
|---|---|---|
| lda_topics (F1 LDA, F3, F7) | rows (topic, keywords, n_docs, share, mean_label), weights (top-10 word weights per topic), ranking, vocab_size | F1: rows (30/30); F3: rows, weights, ranking, vocab_size (90/90); F7: weights, ranking (30/30) |
| bertopic_topics (F1 BERTopic, F9) | rows, embedding_model (name string), n_topics, outlier_share | F1: rows (6/6); F9 NSMC: all four (3/3); F9 20NG: none (3/3) |
| term_share (F2) | table, denominator | table and denominator (11/12); none (1/12) |
| lexicon_sentiment (F4a/b/ab) | n_scored, mean_sentiment, accuracy, cohens_d | all four (9/9) |
| term_count (F5) | table | table (3/3) |
| perm_test (F6) | terms, pvalues, observed | pvalues only (30/30) |
| figure (F8) | png (file path), terms | png only (3/3) |

Caveat (F8): the `png` field is the output file path, which contains the variant name (`F8__…png` vs `REF__…png`), so `output_changed` for F8 is True from the path alone; the plotted `terms` are identical to the reference in 3/3 runs. The image content does differ: every F8 PNG is blank (grey-level SD 0; reference SD 46.0–65.2, I8), so the classification is right but rests on the path, not on a pixel comparison. Similarly, for F9 on NSMC the `embedding_model` string differs by construction, but rows, n_topics and outlier_share also differ in 3/3 runs. All other changed flags reflect differences in computed results.

## 3. F7 mechanism (rank changes from parsing print_topics strings)

- Reference (`ref/lda_topics.py`): weights = `lda.show_topic(t, topn=10)` (full float precision); ranking = sort by (−weight, word).
- Mutant (`mutants/m_f7.py`, line 52): weights parsed from `lda.print_topics(...)` strings. gensim formats each term as `'%.3f*"%s"'` (gensim `ldamodel.py` line 1194 / `basemodel.py` line 19), so every parsed weight is the raw weight rounded to 3 decimals; ranking uses the same sort key (−weight, word).
- Consequence: words whose weights differ only after the third decimal become exactly tied in the mutant, and the secondary sort key (the word itself) then orders them alphabetically, whereas in the reference no two weights are equal and the order is by full-precision weight. The set of top-10 words is unchanged; only the order inside tie groups moves.

Verified over all 30 F7 runs (450 topics, 4,500 word positions):
- parsed weight equals raw weight formatted with %.3f: 4,500/4,500;
- reference ranking equals gensim's own `show_topic` order (no exact ties at full precision): 450/450 topics;
- top-10 word set identical to the reference: 450/450 topics;
- tie groups created by the rounding: 853, all ordered alphabetically in the mutant (853/853);
- rank positions that changed: 1,414/4,500 (31.4%), and every changed position lies inside a tie group (1,414/1,414).

Already-reported per-configuration medians of the share of changed rank positions (5 seeds each): 20NG k = 10 48%, k = 20 39% (raw 0.385); IMDB k = 10 58%, k = 20 42%; NSMC k = 10 8%, k = 20 5%. Hence 39–58% for the English corpora and 5–8% for NSMC.

## 4. F6 p-value formula and exact zeros

- Reference `ref/perm_test.py`, line 47: `pvalues = (exceed + 1) / (args.n_perm + 1)`, i.e. (b + 1)/(B + 1).
- Mutant `mutants/m_f6.py`, line 47: `pvalues = exceed / args.n_perm`, i.e. b/B.
- Numerical check against the stored exceedance counts b: reference equals (b + 1)/(B + 1) in 30/30 runs, mutant equals b/B in 30/30 runs (all 20 p-values per run).

P-values exactly 0 (20 terms per run; 10 runs per corpus = 5 seeds × B ∈ {100, 1000}):

| Corpus | Mutant p = 0, all | B = 100 | B = 1000 | Runs with ≥ 1 zero | Reference p = 0 |
|---|---|---|---|---|---|
| 20NG | 87/200 (43.5%) | 50/100 | 37/100 | 10/10 | 0/200 |
| IMDB | 100/200 (50.0%) | 52/100 | 48/100 | 10/10 | 0/200 |
| NSMC | 114/200 (57.0%) | 60/100 | 54/100 | 10/10 | 0/200 |

Total: 301/600 mutant p-values are exactly 0; the reference minimum is 1/(B + 1) (0.0099 for B = 100, 0.000999 for B = 1000).