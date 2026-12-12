# RQ1 tables (main)

Unique notebooks N = 3130. Shares are notebook-level (>=1 flag); 95% Wilson CIs in brackets. Precision = TP / labelled instances (LLM-assisted inspection (agent)); precision-adjusted share = share x notebook-level precision (labelled notebook = TP if >= 1 labelled instance is TP), 95% interval by Monte Carlo from Jeffreys Beta posteriors (100,000 draws, seed 2026). All values rounded half-up from raw values at the shown precision. Strict precision counts only TP labels with medium/high confidence (sensitivity analysis).

## Table 1. Prevalence and precision per detector

| Detector | Notebooks flagged | Share % [95% CI] | Instances | Labelled | TP | Precision % [95% CI] | Strict precision % [95% CI] | Notebook-level precision % (TP nb / labelled nb) | Adjusted share % [MC 95% CI] |
|---|---:|---|---:|---:|---:|---|---|---|---|
| D1 | 0 | 0.0 [0.0, 0.1] | 0 | 0 | 0 | - - | - - | - (0/0) | - - |
| D2 | 21 | 0.7 [0.4, 1.0] | 35 | 30 | 0 | 0.0 [0.0, 11.4] | 0.0 [0.0, 11.4] | 0.0 (0/20) | 0.0 [0.0, 0.1] |
| D3 | 88 | 2.8 [2.3, 3.5] | 93 | 30 | 29 | 96.7 [83.3, 99.4] | 46.7 [30.2, 63.9] | 96.7 (29/30) | 2.7 [2.1, 3.3] |
| D4 | 10 | 0.3 [0.2, 0.6] | 19 | 19 | 15 | 78.9 [56.7, 91.5] | 47.4 [27.3, 68.3] | 90.0 (9/10) | 0.3 [0.1, 0.5] |
| D5 | 178 | 5.7 [4.9, 6.6] | 458 | 30 | 15 | 50.0 [33.2, 66.8] | 30.0 [16.7, 47.9] | 62.5 (15/24) | 3.6 [2.4, 4.7] |
| D6 | 0 | 0.0 [0.0, 0.1] | 0 | 0 | 0 | - - | - - | - (0/0) | - - |
| D7 | 9 | 0.3 [0.2, 0.5] | 9 | 9 | 7 | 77.8 [45.3, 93.7] | 22.2 [6.3, 54.7] | 77.8 (7/9) | 0.2 [0.1, 0.4] |
| D8 | 7 | 0.2 [0.1, 0.5] | 7 | 7 | 6 | 85.7 [48.7, 97.4] | 71.4 [35.9, 91.8] | 85.7 (6/7) | 0.2 [0.1, 0.4] |
| D9 | 1 | 0.0 [0.0, 0.2] | 2 | 2 | 2 | 100.0 [34.2, 100.0] | 100.0 [34.2, 100.0] | 100.0 (1/1) | 0.0 [0.0, 0.1] |
| D10 | 130 | 4.2 [3.5, 4.9] | 214 | 30 | 12 | 40.0 [24.6, 57.7] | 23.3 [11.8, 40.9] | 40.0 (12/30) | 1.7 [1.0, 2.5] |
| Any D1-D10 | 411 | 13.1 [12.0, 14.4] | | | | | | | |
| Any excl. D10 | 303 | 9.7 [8.7, 10.8] | | | | | | | |

Secondary (descriptive, not a detector): D7d formatted-topic-string parsing without numeric conversion: 41 notebooks (1.3% [1.0, 1.8]), 61 instances.
D9 among notebooks with Hangul text data (n = 105): 1.0% [0.2, 5.2].

## Table 2. Share of notebooks flagged, by query family (%; a notebook counts in every family whose search returned it)

| Family | n | D1 | D2 | D3 | D4 | D5 | D6 | D7 | D8 | D9 | D10 | Any |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| q1 | 545 | 0.0 (0) | 0.4 (2) | 5.5 (30) | 0.2 (1) | 4.6 (25) | 0.0 (0) | 1.7 (9) | 0.6 (3) | 0.0 (0) | 6.4 (35) | 17.6 |
| q2 | 484 | 0.0 (0) | 1.0 (5) | 9.7 (47) | 0.0 (0) | 3.9 (19) | 0.0 (0) | 0.6 (3) | 0.8 (4) | 0.0 (0) | 6.8 (33) | 21.3 |
| q3 | 455 | 0.0 (0) | 0.7 (3) | 0.2 (1) | 0.0 (0) | 5.5 (25) | 0.0 (0) | 0.0 (0) | 0.2 (1) | 0.2 (1) | 4.4 (20) | 10.3 |
| q4 | 565 | 0.0 (0) | 1.4 (8) | 1.8 (10) | 0.0 (0) | 3.0 (17) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 2.5 (14) | 8.3 |
| q5 | 557 | 0.0 (0) | 0.4 (2) | 0.2 (1) | 0.7 (4) | 11.1 (62) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.2 (1) | 4.1 (23) | 14.7 |
| q6 | 316 | 0.0 (0) | 0.0 (0) | 0.3 (1) | 1.6 (5) | 6.0 (19) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 4.7 (15) | 12.3 |
| q7 | 567 | 0.0 (0) | 1.4 (8) | 4.8 (27) | 0.0 (0) | 6.2 (35) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 4.4 (25) | 15.0 |

## Table 3. Co-occurrence (number of notebooks flagged by both; diagonal = flagged by detector)

| | D1 | D2 | D3 | D4 | D5 | D6 | D7 | D8 | D9 | D10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| D1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| D2 | 0 | 21 | 2 | 0 | 4 | 0 | 0 | 0 | 0 | 1 |
| D3 | 0 | 2 | 88 | 0 | 1 | 0 | 1 | 1 | 0 | 2 |
| D4 | 0 | 0 | 0 | 10 | 1 | 0 | 0 | 0 | 0 | 1 |
| D5 | 0 | 4 | 1 | 1 | 178 | 0 | 0 | 0 | 1 | 18 |
| D6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| D7 | 0 | 0 | 1 | 0 | 0 | 0 | 9 | 0 | 0 | 0 |
| D8 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 7 | 0 | 0 |
| D9 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 |
| D10 | 0 | 1 | 2 | 1 | 18 | 0 | 0 | 0 | 0 | 130 |

## Table 4. Duplication and clone statistics

| Statistic | Value |
|---|---|
| Included notebooks (before dedup) | 3157 |
| Unique notebooks (normalized-code hash) | 3130 |
| Exact-duplicate notebook rate | 0.9% |
| Non-trivial code-cell instances (>=40 normalized chars) | 59662 |
| Cell instances shared with >=1 other notebook | 16.4% |
| Cell instances shared across >=2 repositories | 12.7% |
| Notebooks with >=1 cross-repo shared cell | 38.8% [37.1, 40.5] |

| Detector | Instances | In cross-repo shared cell | Share % |
|---|---:|---:|---:|
| D1 | 0 | 0 | - |
| D2 | 35 | 2 | 5.7 |
| D3 | 93 | 32 | 34.4 |
| D4 | 19 | 0 | 0.0 |
| D5 | 458 | 11 | 2.4 |
| D6 | 0 | 0 | - |
| D7 | 9 | 0 | 0.0 |
| D8 | 7 | 0 | 0.0 |
| D9 | 2 | 0 | 0.0 |
| D10 | 214 | 10 | 4.7 |
