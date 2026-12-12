# Revision R1: post-hoc analyses for RQ1 (repository mining)

All analyses in this file are **post-hoc (review R1)**. They were run on 2026-12-12 after the main analysis, on the same frozen data (`data/main`, N = 3,130 unique notebooks), and are logged in `docs/deviations.md`. Rounding rule for every number here and in `tables.md`: values are computed raw and rounded once, half-up, at the shown precision. Percentages in this file are shown with 2 decimals unless stated otherwise. Code: `code/revision_r1.py` (analyses) and `code/revision_r1_md.py` (this file). Machine-readable output: `revision_R1.json`, `revision_R1_rounding_changes.csv`, `revision_R1_sampling.csv`.

## 1. Rounding

Cause: `analyze.py` rounded Wilson bounds and shares to 4 decimals of a proportion when it wrote `summary.json`. The table script then rounded again to 1 decimal of a percentage with Python formatting, which rounds the binary value. That is double rounding. Fix: `summary.json` now stores raw values. The table script rounds once, half-up, from the shortest decimal representation of the raw value (`analyze.hu`). `tables.md` was regenerated; the previous version is kept privately in `data/main/pre_R1/`.

Cells of `tables.md` whose displayed value changed (7; also in `revision_R1_rounding_changes.csv`):

| Table | Row | Column | Old | New |
|---|---|---|---|---|
| Table 1 | D2 | Precision % [95% CI] | 0.0 [0.0, 11.3] | 0.0 [0.0, 11.4] |
| Table 1 | D2 | Strict precision % [95% CI] | 0.0 [0.0, 11.3] | 0.0 [0.0, 11.4] |
| Table 1 | D4 | Precision % [95% CI] | 79.0 [56.7, 91.5] | 78.9 [56.7, 91.5] |
| Table 1 | D5 | Precision % [95% CI] | 50.0 [33.1, 66.8] | 50.0 [33.2, 66.8] |
| Table 1 | D7 | Share % [95% CI] | 0.3 [0.1, 0.5] | 0.3 [0.2, 0.5] |
| Table 2 | q1 | D8 | 0.5 (3) | 0.6 (3) |
| Table 2 | q6 | D10 | 4.8 (15) | 4.7 (15) |

Replaced column: "Adjusted share % [rough interval]" (product of bounds) became "Notebook-level precision" and "Adjusted share % [MC 95% CI]" (section 3). Every value in that column therefore changed by definition. The old values are not listed cell by cell.

Raw values for the items named by the reviewer (percent, 4 decimals):

| Quantity | Raw % | At 1 decimal (half-up) | At integer (half-up) |
|---|---:|---:|---:|
| D2 precision CI upper (%) | 11.3513 | 11.4 | 11 |
| D7 share CI lower (%) | 0.1514 | 0.2 | 0 |
| D4 precision CI upper (%) | 91.4923 | 91.5 | 91 |
| D4 instance-level adjusted share, old definition share x instance precision (%) | 0.2522 | 0.3 | 0 |
| D4 notebook-level adjusted share, new definition (%) | 0.2875 | 0.3 | 0 |

Note: D4 precision upper bound 91.49% displays as 91.5 at 1 decimal (unchanged in `tables.md`) and as 91 at integer precision. The old D4 adjusted value 0.252% was the instance-level product; under the new notebook-level definition it is 0.288% (0.3 at 1 decimal).

## 2. Wilson 95% intervals for zero and small counts

| Quantity | k/n | Estimate % | Wilson 95% CI % |
|---|---|---:|---|
| D1 share 0/3130 | 0/3130 | 0.00 | [0.00, 0.12] |
| D6 share 0/3130 | 0/3130 | 0.00 | [0.00, 0.12] |
| D9 precision 2/2 | 2/2 | 100.00 | [34.24, 100.00] |
| D9 among Hangul-data notebooks | 1/105 | 0.95 | [0.17, 5.20] |

For k = 0 the Wilson lower bound is 0 (the code returns a floating-point value of about 1e-19).

## 3. Notebook-level precision-adjusted share

Check from the data: all 157 labelled instances come from unique (deduplicated) representative notebooks (`True`). The 27 exact-duplicate copies were not in the sampling pool. Sampling was at the instance level (up to 30 instances per detector), so some notebooks contributed more than one labelled instance.

Definition: a labelled notebook counts as TP for detector d if at least one of its labelled instances of d is TP. Unlabelled instances are ignored, so this is conservative when a notebook has only FP-labelled instances. Notebook-level precision = TP notebooks / labelled notebooks. Adjusted share = share × notebook-level precision. The 95% interval is a Monte Carlo percentile interval: 100,000 draws of share ~ Beta(k+½, N−k+½) times precision ~ Beta(t+½, m−t+½) (Jeffreys posteriors, seed 2026). It replaces the earlier product of Wilson bounds. For D4, D7, D8 and D9 every flagged instance was labelled, so their precision is a census of the flagged notebooks. The Beta draw still treats it as a sample (superpopulation view), which is conservative.

| Detector | Flagged notebooks | Labelled instances | Labelled notebooks | Notebooks with >1 labelled instance | Mixed TP/FP notebooks | Notebook-level precision % [Wilson CI] | Share % | Adjusted share % [MC 95% CI] |
|---|---:|---:|---:|---:|---:|---|---:|---|
| D1 | 0 | 0 | 0 | - | - | - | 0.00 | - |
| D2 | 21 | 30 | 20 | 6 | 0 | 0.00 (0/20) [0.00, 16.11] | 0.67 | 0.00 [0.00, 0.08] |
| D3 | 88 | 30 | 30 | 0 | 0 | 96.67 (29/30) [83.33, 99.41] | 2.81 | 2.72 [2.13, 3.30] |
| D4 | 10 | 19 | 10 | 4 | 1 | 90.00 (9/10) [59.58, 98.21] | 0.32 | 0.29 [0.13, 0.50] |
| D5 | 178 | 30 | 24 | 3 | 1 | 62.50 (15/24) [42.71, 78.84] | 5.69 | 3.55 [2.36, 4.71] |
| D6 | 0 | 0 | 0 | - | - | - | 0.00 | - |
| D7 | 9 | 9 | 9 | 0 | 0 | 77.78 (7/9) [45.26, 93.68] | 0.29 | 0.22 [0.09, 0.42] |
| D8 | 7 | 7 | 7 | 0 | 0 | 85.71 (6/7) [48.69, 97.43] | 0.22 | 0.19 [0.07, 0.37] |
| D9 | 1 | 2 | 1 | 1 | 0 | 100.00 (1/1) [20.65, 100.00] | 0.03 | 0.03 [0.00, 0.12] |
| D10 | 130 | 30 | 30 | 0 | 0 | 40.00 (12/30) [24.59, 57.68] | 4.15 | 1.66 [0.98, 2.49] |

An overall "any of D1–D9 (or D1–D10)" precision-adjusted share is **not identifiable** from these data and is not reported. Precision was labelled separately per detector. For a notebook flagged by several detectors, the probability that at least one flag is a TP depends on the joint TP status of its flags, which was not sampled. Summing or combining per-detector adjusted shares would assume independence or disjointness, and neither was checked.

## 4. Sampling flow per query family

| Family | API hits | Unique files | Eligible (non-fork, not pilot) | Sampled (target 572) | Downloaded | Included | Unique within family |
|---|---:|---:|---:|---:|---:|---:|---:|
| q1 | 3600 | 2937 | 2912 | 572 | 572 | 521 | 517 |
| q2 | 2876 | 2323 | 2301 | 572 | 572 | 488 | 484 |
| q3 | 3577 | 3253 | 3230 | 572 | 572 | 451 | 451 |
| q4 | 3600 | 2995 | 2966 | 572 | 572 | 566 | 561 |
| q5 | 3600 | 2890 | 2867 | 572 | 572 | 559 | 552 |
| q6 | 2529 | 2043 | 2021 | 572 | 572 | 320 | 316 |
| q7 | 3900 | 3242 | 3219 | 572 | 572 | 551 | 546 |
| All (distinct) | 23682 | 18015 | | 3696 | 3696 | 3157 | 3130 |

Why 7 × 572 = 4004 sampling targets gave 3696 downloads: the same file was often returned by several query families. A file counts toward the quota of every family whose search returned it, so the family slots overlap. Of the 3696 distinct files, 3414 were sampled for one family, 256 for two and 26 for three. That accounts exactly for the difference: 256×1 + 26×2 = 308 = 4004 − 3696. There were no download failures (0 failed). The download log has 4004 records, one per family slot. 282 files have more than one record, because a slot whose file was already fetched for another family is logged as 'cached'. Per-family included/unique counts overlap for the same reason; the "All" row counts distinct notebooks. Exclusion after download (3696 to 3157) is mostly 'no target-library use in code' (514). Family q6 has the largest drop (320 of 572 included). Its 252 exclusions are 251 'no target-library use' and 1 other (invalid JSON). Of the 251 no-target-use exclusions, 232 contain the lexicon term in cell outputs but not in comment-stripped code, typically an NLTK data-download log listing opinion_lexicon. The code search indexes outputs too.

## 5. Repository dependence

Unique notebooks: 3130; unique repositories: 2807. Notebooks per repository: median 1, mean 1.12, max 13. 2572 repositories contribute one notebook. 6 repositories have ≥5 notebooks, holding 1.37% of notebooks.

Repository-cluster bootstrap: repositories were resampled with replacement and the share recomputed as flagged / notebooks (2,000 resamples, seed 2026, percentile 95% CI).

| Outcome | k | Share % | Wilson 95% CI (notebooks iid) | Cluster-bootstrap 95% CI |
|---|---:|---:|---|---|
| Any D1–D10 | 411 | 13.13 | [11.99, 14.36] | [11.86, 14.46] |
| Any excl. D10 | 303 | 9.68 | [8.69, 10.77] | [8.61, 10.77] |
| D3 | 88 | 2.81 | [2.29, 3.45] | [2.23, 3.41] |
| D5 | 178 | 5.69 | [4.93, 6.55] | [4.85, 6.57] |
| D10 | 130 | 4.15 | [3.51, 4.91] | [3.33, 5.09] |

Sensitivity, collapsing identical flagged cells: for each detector, flagged instances in identical normalized code cells (same `cell_hash`) count once. Only one notebook (the smallest hashed id) is kept per identical flagged cell. A notebook is dropped when all its flags for that detector sit in cells kept for another notebook. Cells under 40 normalized characters have no hash and are never collapsed. Two variants: dropped notebooks removed from numerator and denominator, or from the numerator only. For "any", a notebook stays flagged if it keeps at least one detector after collapsing.

| Detector | Flagged | Identical-cell groups (>1 nb) | of which span >1 repo | Notebooks dropped | Flagged after collapse | Share % [Wilson] drop num+denom | Share % [Wilson] drop num only |
|---|---:|---:|---:|---:|---:|---|---|
| D1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| D2 | 21 | 1 | 1 | 1 | 20 | 0.6% [0.4, 1.0] | 0.6% [0.4, 1.0] |
| D3 | 88 | 8 | 8 | 23 | 65 | 2.1% [1.6, 2.7] | 2.1% [1.6, 2.6] |
| D4 | 10 | 1 | 0 | 0 | 10 | 0.3% [0.2, 0.6] | 0.3% [0.2, 0.6] |
| D5 | 178 | 5 | 3 | 8 | 170 | 5.4% [4.7, 6.3] | 5.4% [4.7, 6.3] |
| D6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| D7 | 9 | 0 | 0 | 0 | 9 | 0.3% [0.2, 0.5] | 0.3% [0.2, 0.5] |
| D8 | 7 | 0 | 0 | 0 | 7 | 0.2% [0.1, 0.5] | 0.2% [0.1, 0.5] |
| D9 | 1 | 0 | 0 | 0 | 1 | 0.0% [0.0, 0.2] | 0.0% [0.0, 0.2] |
| D10 | 130 | 12 | 5 | 14 | 116 | 3.7% [3.1, 4.4] | 3.7% [3.1, 4.4] |
| Any D1–D10 | 411 | | | 42 | 369 | 11.9% [10.9, 13.1] | 11.8% [10.7, 13.0] |
| Any excl. D10 | 303 | | | 31 | 272 | 8.8% [7.8, 9.8] | 8.7% [7.8, 9.7] |

(Shares in this sensitivity table are shown at 1 decimal.)

## 6. Per-cell parse fallback vs whole-notebook parse

390 unique notebooks needed the per-cell fallback (the concatenated code did not parse). Across them, 927 of 14372 code cells could not be parsed and were skipped.

| Group | n | Any D1–D10 % [Wilson] | Any excl. D10 % [Wilson] | D1 | D2 | D3 | D4 | D5 | D6 | D7 | D8 | D9 | D10 |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| per_cell | 390 | 17.2% [13.8, 21.2] | 12.8% [9.9, 16.5] | 0 (0.0%) | 2 (0.5%) | 20 (5.1%) | 1 (0.3%) | 27 (6.9%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 22 (5.6%) |
| concat | 2740 | 12.6% [11.4, 13.8] | 9.2% [8.2, 10.4] | 0 (0.0%) | 19 (0.7%) | 68 (2.5%) | 9 (0.3%) | 151 (5.5%) | 0 (0.0%) | 9 (0.3%) | 7 (0.3%) | 1 (0.0%) | 108 (3.9%) |

Detector cells show notebooks flagged (share %, 1 decimal).

## 7. Synthetic detection sensitivity (exploratory)

Each RQ2 script (`rq2_rq3_injection/code/ref/*.py`, `mutants/m_*.py`) was wrapped as a one-cell notebook in memory and passed through `detect.py` unchanged. D9 needs Hangul text data in code literals or outputs. The scripts load the Korean corpus from files, so they contain no Hangul literals. D9 is therefore shown under the strict rule and with Hangul data forced on, as a notebook run on the Korean corpus would show Korean output.

| Mutant | Script | Intended detector | Flags (strict) | New vs reference (strict) | Intended fired (strict) | Intended fired (Hangul forced) |
|---|---|---|---|---|---|---|
| F1g | lda_topics.py | D1 | - | - | no | no |
| F1b | bertopic_topics.py | D1 | D1 | D1 | yes | yes |
| F2 | term_share.py | D2 | D2 | D2 | yes | yes |
| F3_005 | lda_topics.py | D3 | D3 | D3 | yes | yes |
| F3_010 | lda_topics.py | D3 | D3 | D3 | yes | yes |
| F3_020 | lda_topics.py | D3 | D3 | D3 | yes | yes |
| F4a | lexicon_sentiment.py | (none) | - | - | - | - |
| F4b | lexicon_sentiment.py | D4 | - | - | no | no |
| F4ab | lexicon_sentiment.py | D4 | - | - | no | no |
| F5 | term_count.py | D5 | D5 | - | yes | yes |
| F6 | perm_test.py | D6 | - | - | no | no |
| F7 | lda_topics.py | D7 | D7 | D7 | yes | yes |
| F8 | figure.py | D8 | D8 | D8 | yes | yes |
| F9 | bertopic_topics.py | D9 | - | - | no | yes |

| Reference script | Flags (strict) | Flags (Hangul forced) |
|---|---|---|
| bertopic_topics.py | - | D9 |
| figure.py | - | - |
| lda_topics.py | - | - |
| lexicon_sentiment.py | - | - |
| perm_test.py | - | - |
| term_count.py | D5 | D5 |
| term_share.py | - | - |

Summary: the intended detector fired on 8 of 13 mutants with a mapped detector under the strict rule, and on 9 of 13 with Hangul forced. F4a (tokenizer/lexicon mismatch) has no corresponding detector. The reference scripts produced one false positive under the strict rule: D5 on `term_count.py`, where `doc.count(term)` runs over token lists but the variable name `doc` triggers the raw-string name heuristic. That makes the F5 detection non-discriminating. With Hangul forced, D9 also fires on the `bertopic_topics.py` reference, whose model table names `all-MiniLM-L6-v2` for the English corpus.

Why misses occur (from the rule text): F1g shifts a Python list index (`topic_words[tid - 1]`), while D1 only covers topic-id arguments of `get_topic`/`show_topic`/`get_topic_terms`/`get_document_topics`. F4b/F4ab assign 0.0 through a conditional expression (`np.mean(matched) if matched else 0.0`), which is not one of the D4 patterns. F6 accumulates `exceed += (...) >= (...)` in a loop and divides afterwards (`exceed / n_perm`), and D6 only recognises the comparison inside the division or mean expression. F9 has no Hangul literal in the script.

**Semantic-preserving variants** (one-cell or two-cell notebooks built from the mutant):

| Fault | Detector | Variant | Detector fires |
|---|---|---|---|
| F1b | D1 | original mutant | yes |
| F1b | D1 | v1 rename (tid->k, topic_model->tm) | yes |
| F1b | D1 | v2 intermediate variable (nxt = tid + 1; get_topic(nxt)) | no |
| F1b | D1 | v3 split across two cells | yes |
| F2 | D2 | original mutant | yes |
| F2 | D2 | v1 rename (X->dtm, vectorizer->cv, denominator->total_n) | yes |
| F2 | D2 | v2 intermediate variable (Xc = X.tocsr(); denominator = Xc.sum()) | yes |
| F2 | D2 | v3 split across two cells | yes |
| F5 | D5 | original mutant | yes |
| F5 | D5 | v1 rename (doc->x, raw_docs->lowered) | no |
| F5 | D5 | v2 intermediate variable (loop: s = doc; total += s.count(term)) | yes |
| F5 | D5 | v3 split across two cells | yes |

D1 is syntactic: an intermediate variable for `tid + 1` defeats it. D2 survives renaming, an intermediate variable and a cell split, because its name-based data flow is notebook-wide. D5 depends on a variable-name heuristic: renaming the comprehension variable `doc` to `x` defeats it, while the intermediate variable `s` keeps it firing only because `s` is on the text-name list.

## 8. Anonymised real examples (labelled TPs)

Omitted from the public replication package: the excerpts are code from mined notebooks, which are not redistributed. The shortened, translated excerpts that appear in the manuscript are the only published versions.

## Two-rater range (post-hoc, review R1)

This uses the same notebook-level method as section 3. A labelled notebook counts as TP if at least one of its labelled instances is TP. Adjusted share = share × notebook-level precision. The 95% interval is a Monte Carlo percentile interval from Jeffreys Beta posteriors (100,000 draws, seed 2026). Rater 1 is the agent (existing labels). Rater 2 is an independent, blind rater from a different model family (`rater2/rater2_labels.csv`; agreement in `rater_agreement_R1.md`), with IND counted as not TP. The lower bound counts only instances that both raters labelled TP; the upper bound counts instances that either rater labelled TP. Cells show adjusted share % [95% MC interval] (TP notebooks / labelled notebooks); percentages are rounded half-up to 2 decimals. Output: `rater_range_R1.json`.

| Detector | Flagged nb | Share % | (a) Rater 1 | (b) Rater 2 | (c) Lower: both TP | (d) Upper: either TP |
|---|---:|---:|---|---|---|---|
| D1 | 0 | 0.00 | - | - | - | - |
| D2 | 21 | 0.67 | 0.00 [0.00, 0.08] (0/20) | 0.00 [0.00, 0.08] (0/20) | 0.00 [0.00, 0.08] (0/20) | 0.00 [0.00, 0.08] (0/20) |
| D3 | 88 | 2.81 | 2.72 [2.13, 3.30] (29/30) | 0.09 [0.01, 0.41] (1/30) | 0.09 [0.01, 0.41] (1/30) | 2.72 [2.13, 3.30] (29/30) |
| D4 | 10 | 0.32 | 0.29 [0.13, 0.50] (9/10) | 0.13 [0.04, 0.29] (4/10) | 0.13 [0.04, 0.29] (4/10) | 0.29 [0.13, 0.50] (9/10) |
| D5 | 178 | 5.69 | 3.55 [2.36, 4.71] (15/24) | 2.84 [1.73, 4.05] (12/24) | 2.61 [1.53, 3.83] (11/24) | 3.79 [2.59, 4.92] (16/24) |
| D6 | 0 | 0.00 | - | - | - | - |
| D7 | 9 | 0.29 | 0.22 [0.09, 0.42] (7/9) | 0.06 [0.01, 0.20] (2/9) | 0.06 [0.01, 0.20] (2/9) | 0.22 [0.09, 0.42] (7/9) |
| D8 | 7 | 0.22 | 0.19 [0.07, 0.37] (6/7) | 0.19 [0.07, 0.37] (6/7) | 0.19 [0.07, 0.37] (6/7) | 0.19 [0.07, 0.37] (6/7) |
| D9 | 1 | 0.03 | 0.03 [0.00, 0.12] (1/1) | 0.00 [0.00, 0.06] (0/1) | 0.00 [0.00, 0.06] (0/1) | 0.03 [0.00, 0.12] (1/1) |
| D10 | 130 | 4.15 | 1.66 [0.98, 2.49] (12/30) | 2.22 [1.44, 3.06] (16/30) | 1.25 [0.65, 2.04] (9/30) | 2.63 [1.82, 3.47] (19/30) |

D1 and D6 had no flags. No combined any-detector range is reported, for the reason given in section 3.
