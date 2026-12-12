# RQ1 tables (pilot)

Unique notebooks N = 128. Shares are notebook-level (>=1 flag); 95% Wilson CIs in brackets. Precision = TP / labelled instances (LLM-assisted inspection (agent)); precision-adjusted share = share x notebook-level precision (labelled notebook = TP if >= 1 labelled instance is TP), 95% interval by Monte Carlo from Jeffreys Beta posteriors (100,000 draws, seed 2026). All values rounded half-up from raw values at the shown precision. Strict precision counts only TP labels with medium/high confidence (sensitivity analysis).

## Table 1. Prevalence and precision per detector

| Detector | Notebooks flagged | Share % [95% CI] | Instances | Labelled | TP | Precision % [95% CI] | Strict precision % [95% CI] | Notebook-level precision % (TP nb / labelled nb) | Adjusted share % [MC 95% CI] |
|---|---:|---|---:|---:|---:|---|---|---|---|
| D1 | 0 | 0.0 [0.0, 2.9] | 0 | 0 | 0 | - - | - - | - (0/0) | - - |
| D2 | 0 | 0.0 [0.0, 2.9] | 0 | 0 | 0 | - - | - - | - (0/0) | - - |
| D3 | 3 | 2.3 [0.8, 6.7] | 3 | 3 | 3 | 100.0 [43.9, 100.0] | 100.0 [43.9, 100.0] | 100.0 (3/3) | 2.3 [0.5, 5.6] |
| D4 | 0 | 0.0 [0.0, 2.9] | 0 | 0 | 0 | - - | - - | - (0/0) | - - |
| D5 | 4 | 3.1 [1.2, 7.8] | 8 | 8 | 6 | 75.0 [40.9, 92.9] | 62.5 [30.6, 86.3] | 75.0 (3/4) | 2.3 [0.6, 5.7] |
| D6 | 0 | 0.0 [0.0, 2.9] | 0 | 0 | 0 | - - | - - | - (0/0) | - - |
| D7 | 0 | 0.0 [0.0, 2.9] | 0 | 0 | 0 | - - | - - | - (0/0) | - - |
| D8 | 0 | 0.0 [0.0, 2.9] | 0 | 0 | 0 | - - | - - | - (0/0) | - - |
| D9 | 0 | 0.0 [0.0, 2.9] | 0 | 0 | 0 | - - | - - | - (0/0) | - - |
| D10 | 0 | 0.0 [0.0, 2.9] | 0 | 0 | 0 | - - | - - | - (0/0) | - - |
| Any D1-D10 | 7 | 5.5 [2.7, 10.9] | | | | | | | |
| Any excl. D10 | 7 | 5.5 [2.7, 10.9] | | | | | | | |

Secondary (descriptive, not a detector): D7d formatted-topic-string parsing without numeric conversion: 3 notebooks (2.3% [0.8, 6.7]), 5 instances.
D9 among notebooks with Hangul text data (n = 4): 0.0% [0.0, 49.0].

## Table 2. Share of notebooks flagged, by query family (%; a notebook counts in every family whose search returned it)

| Family | n | D1 | D2 | D3 | D4 | D5 | D6 | D7 | D8 | D9 | D10 | Any |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| q1 | 22 | 0.0 (0) | 0.0 (0) | 4.5 (1) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 4.5 |
| q2 | 21 | 0.0 (0) | 0.0 (0) | 14.3 (3) | 0.0 (0) | 4.8 (1) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 19.0 |
| q3 | 18 | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 |
| q4 | 28 | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 |
| q5 | 21 | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 9.5 (2) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 9.5 |
| q6 | 13 | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 7.7 (1) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 7.7 |
| q7 | 22 | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 (0) | 0.0 |

## Table 3. Co-occurrence (number of notebooks flagged by both; diagonal = flagged by detector)

| | D1 | D2 | D3 | D4 | D5 | D6 | D7 | D8 | D9 | D10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| D1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| D2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| D3 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| D4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| D5 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| D6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| D7 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| D8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| D9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| D10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Table 4. Duplication and clone statistics

| Statistic | Value |
|---|---|
| Included notebooks (before dedup) | 129 |
| Unique notebooks (normalized-code hash) | 128 |
| Exact-duplicate notebook rate | 0.8% |
| Non-trivial code-cell instances (>=40 normalized chars) | 2189 |
| Cell instances shared with >=1 other notebook | 4.5% |
| Cell instances shared across >=2 repositories | 2.6% |
| Notebooks with >=1 cross-repo shared cell | 21.9% [15.6, 29.8] |

| Detector | Instances | In cross-repo shared cell | Share % |
|---|---:|---:|---:|
| D1 | 0 | 0 | - |
| D2 | 0 | 0 | - |
| D3 | 3 | 0 | 0.0 |
| D4 | 0 | 0 | - |
| D5 | 8 | 0 | 0.0 |
| D6 | 0 | 0 | - |
| D7 | 0 | 0 | - |
| D8 | 0 | 0 | - |
| D9 | 0 | 0 | - |
| D10 | 0 | 0 | - |
