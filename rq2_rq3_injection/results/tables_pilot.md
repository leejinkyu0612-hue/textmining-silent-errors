# Fault-injection results (pilot)

Grid: `{'n': 1000, 'seeds': [1], 'ks': [10], 'bt_seeds': [1], 'ms': [100, 300, 1000, 5000], 'n_perms': [100, 1000]}`; bootstrap reps: 1000 (document resampling, seed 2026). Values over seeds are median [Q1, Q3].

## RQ2: effect of each injected fault

### F1 topic-id off-by-one

Mean absolute share error: point estimate, median [Q1, Q3] over seeds (no bootstrap CI, by decision).

| model | corpus | k | rows | rows with keywords from another topic | mean abs. diff. in displayed doc share | Spearman rho displayed vs true size | most-negative topic agrees |
|---|---|---|---|---|---|---|---|
| LDA (gensim) | 20ng | 10 | 10 | 1.000 | 0.028 | 0.273 | NA |
| LDA (gensim) | imdb | 10 | 10 | 1.000 | 0.093 | 0.006 | 0.000 |
| LDA (gensim) | nsmc | 10 | 10 | 1.000 | 0.090 | -0.333 | 0.000 |
| BERTopic | 20ng | - | 21 | 1.000 | 0.015 | 0.999 | NA |
| BERTopic | nsmc | - | 16 | 1.000 | 0.024 | 0.997 | 0.000 |

### F2 truncated-vocabulary denominator (top-20 term shares)

| corpus | m | inflation ratio median (min-max) | 95% CI | in-vocabulary token share |
|---|---|---|---|---|
| 20ng | 100 | 6.112 (6.112-6.112) | [5.834, 6.427] | 0.164 |
| 20ng | 300 | 3.380 (3.380-3.380) | [3.260, 3.509] | 0.296 |
| 20ng | 1000 | 1.996 (1.996-1.996) | [1.949, 2.045] | 0.501 |
| 20ng | 5000 | 1.217 (1.217-1.217) | [1.205, 1.229] | 0.822 |
| imdb | 100 | 4.348 (4.348-4.348) | [4.239, 4.477] | 0.230 |
| imdb | 300 | 2.722 (2.722-2.722) | [2.671, 2.779] | 0.367 |
| imdb | 1000 | 1.769 (1.769-1.769) | [1.747, 1.793] | 0.565 |
| imdb | 5000 | 1.192 (1.192-1.192) | [1.185, 1.199] | 0.839 |
| nsmc | 100 | 2.174 (2.174-2.174) | [2.089, 2.267] | 0.460 |
| nsmc | 300 | 1.576 (1.576-1.576) | [1.530, 1.625] | 0.634 |
| nsmc | 1000 | 1.167 (1.167-1.167) | [1.152, 1.185] | 0.857 |
| nsmc | 5000 | 1.000 (1.000-1.000) | [1.000, 1.000] | 1.000 |

### F3 aggressive document-frequency filter (reference no_above=0.5)

| corpus | k | no_above | ref top-10 words removed | vocab ref -> mut | NPMI ref | NPMI mut | matched Jaccard |
|---|---|---|---|---|---|---|---|
| 20ng | 10 | 0.05 | 0.429 | 2410 -> 2334 | -0.052 | -0.159 | 0.121 |
| imdb | 10 | 0.05 | 0.865 | 3244 -> 3005 | -0.006 | -0.379 | 0.011 |
| nsmc | 10 | 0.05 | 0.012 | 120 -> 119 | -0.361 | -0.398 | 0.138 |
| 20ng | 10 | 0.1 | 0.238 | 2410 -> 2391 | -0.052 | -0.164 | 0.133 |
| imdb | 10 | 0.1 | 0.784 | 3244 -> 3171 | -0.006 | -0.201 | 0.022 |
| nsmc | 10 | 0.1 | 0.012 | 120 -> 119 | -0.361 | -0.398 | 0.138 |
| 20ng | 10 | 0.2 | 0.048 | 2410 -> 2407 | -0.052 | -0.060 | 0.239 |
| imdb | 10 | 0.2 | 0.486 | 3244 -> 3223 | -0.006 | -0.043 | 0.078 |
| nsmc | 10 | 0.2 | 0.012 | 120 -> 119 | -0.361 | -0.398 | 0.138 |

Noise floor (reference vs reference with another seed, matched Jaccard): needs >= 2 seeds (main run)

### F4 lexicon-tokenizer mismatch (a) and unmatched-as-zero (b)

F4a = noun-only lookup; F4b = unmatched docs scored 0; F4ab = both. 'reported' accuracy = what the script prints (docs with a non-missing score).

| corpus/lexicon | variant | doc coverage | token match rate | mean sentiment (diff, 95% CI) | accuracy reported (diff, 95% CI) | accuracy all docs | accuracy covered | Cohen's d (diff, 95% CI) |
|---|---|---|---|---|---|---|---|---|
| imdb/huliu | REF | 0.998 | 0.136 | 0.005 | 0.737 | 0.706 | 0.737 | 1.238 |
| imdb/huliu | F4a | 0.936 | 0.094 | -0.263 (-0.269, [-0.300, -0.237]) | 0.610 (-0.127, [-0.158, -0.096]) | 0.521 | 0.610 | 0.516 (-0.722, [-0.870, -0.596]) |
| imdb/vader | REF | 0.999 | 0.145 | 0.372 | 0.697 | 0.696 | 0.697 | 1.127 |
| imdb/vader | F4a | 0.951 | 0.108 | 0.122 (-0.251, [-0.311, -0.185]) | 0.564 (-0.133, [-0.167, -0.102]) | 0.534 | 0.564 | 0.325 (-0.802, [-0.933, -0.680]) |
| nsmc/knu | REF | 0.659 | 0.162 | 0.166 | 0.683 | 0.417 | 0.683 | 0.867 |
| nsmc/knu | F4a | 0.319 | 0.098 | 0.300 (0.135, [-0.017, 0.276]) | 0.636 (-0.046, [-0.089, -0.003]) | 0.200 | 0.636 | 0.670 (-0.197, [-0.380, 0.005]) |
| imdb/huliu | F4b | 0.998 | 0.136 | 0.005 (-0.000, [-0.000, 0.000]) | 0.736 (-0.001, [-0.004, 0.000]) | 0.706 | 0.737 | 1.236 (-0.002, [-0.005, 0.000]) |
| imdb/vader | F4b | 0.999 | 0.145 | 0.372 (-0.000, [-0.001, 0.000]) | 0.696 (-0.001, [-0.002, 0.000]) | 0.696 | 0.697 | 1.125 (-0.002, [-0.008, 0.000]) |
| nsmc/knu | F4b | 0.659 | 0.162 | 0.109 (-0.057, [-0.094, -0.020]) | 0.617 (-0.066, [-0.088, -0.045]) | 0.417 | 0.683 | 0.679 (-0.188, [-0.245, -0.142]) |
| imdb/huliu | F4ab | 0.936 | 0.094 | -0.247 (-0.252, [-0.282, -0.222]) | 0.597 (-0.140, [-0.172, -0.109]) | 0.521 | 0.610 | 0.506 (-0.731, [-0.877, -0.607]) |
| imdb/vader | F4ab | 0.951 | 0.108 | 0.116 (-0.257, [-0.313, -0.193]) | 0.556 (-0.141, [-0.176, -0.108]) | 0.534 | 0.564 | 0.315 (-0.812, [-0.941, -0.692]) |
| nsmc/knu | F4ab | 0.319 | 0.098 | 0.096 (-0.070, [-0.155, 0.019]) | 0.541 (-0.142, [-0.180, -0.105]) | 0.200 | 0.636 | 0.360 (-0.506, [-0.666, -0.369]) |

### F5 substring vs token matching (top-50 terms)

| corpus | overcount ratio median [Q1, Q3] | max | aggregate ratio (95% CI) | terms with ratio > 1.05 |
|---|---|---|---|---|
| 20ng | 1.421 [1.095, 1.734] | 9.649 | 1.657 [1.622, 1.691] | 0.800 |
| imdb | 1.155 [1.015, 1.812] | 6.734 | 1.479 [1.463, 1.495] | 0.600 |
| nsmc | 1.000 [1.000, 1.082] | 2.545 | 1.072 [1.056, 1.090] | 0.400 |

### F6 permutation p-value without +1 (20 term tests per run)

| corpus | n_perm | share of reported p = 0 | reference minimum p |
|---|---|---|---|
| 20ng | 100 | 0.400 | 0.0099 |
| 20ng | 1000 | 0.250 | 0.0010 |
| imdb | 100 | 0.250 | 0.0099 |
| imdb | 1000 | 0.100 | 0.0010 |
| nsmc | 100 | 0.250 | 0.0099 |
| nsmc | 1000 | 0.150 | 0.0010 |

### F7 weights parsed from print_topics strings (3 decimals)

| corpus | k | topics with a tie | words in a tie | rank positions changed | topics with rank change |
|---|---|---|---|---|---|
| 20ng | 10 | 1.000 | 0.720 | 0.500 | 1.000 |
| imdb | 10 | 1.000 | 0.730 | 0.460 | 1.000 |
| nsmc | 10 | 0.600 | 0.200 | 0.080 | 0.400 |

### F8 show() before savefig() (inline backend)

| corpus | pixel std reference | pixel std mutant |
|---|---|---|
| 20ng | 64.6 | 0.0 |
| imdb | 54.4 | 0.0 |
| nsmc | 45.7 | 0.0 |

### F9 English-only embedding model

| corpus | seed | variant | topics | outlier share | largest topic share | normalized size entropy | NPMI |
|---|---|---|---|---|---|---|---|
| 20ng | 1 | REF | 20 | 0.312 | 0.101 | 0.935 | -0.055 |
| 20ng | 1 | F9 | 20 | 0.312 | 0.101 | 0.935 | -0.055 |
| nsmc | 1 | REF | 15 | 0.377 | 0.149 | 0.857 | -0.370 |
| nsmc | 1 | F9 | 5 | 0.000 | 0.866 | 0.357 | -0.346 |

## RQ3: detection

Completion: `{'runs_with_output': 84, 'jobs_logged': 84, 'nonzero_returncode': 0, 'mutant_runs_completed': 52}`

### Invariant checks: detection rate per mutant (Wilson 95% CI)

Detection is reported over all mutant runs and, separately, over runs whose reported output differs from the reference (non-equivalent runs).

| mutant | any check flags | target check flags | target check, lower / upper sensitivity | any check, runs where output changed |
|---|---|---|---|---|
| F1b | 2/2 = 1.00 [0.34, 1.00] | 2/2 = 1.00 [0.34, 1.00] | NA / NA | 2/2 = 1.00 [0.34, 1.00] |
| F1g | 3/3 = 1.00 [0.44, 1.00] | 3/3 = 1.00 [0.44, 1.00] | NA / NA | 3/3 = 1.00 [0.44, 1.00] |
| F2 | 11/12 = 0.92 [0.65, 0.99] | 11/12 = 0.92 [0.65, 0.99] | NA / NA | 11/11 = 1.00 [0.74, 1.00] |
| F3_005 | 2/3 = 0.67 [0.21, 0.94] | 2/3 = 0.67 [0.21, 0.94] | 2/3 = 0.67 [0.21, 0.94] / 2/3 = 0.67 [0.21, 0.94] | 2/3 = 0.67 [0.21, 0.94] |
| F3_010 | 1/3 = 0.33 [0.06, 0.79] | 1/3 = 0.33 [0.06, 0.79] | 2/3 = 0.67 [0.21, 0.94] / 1/3 = 0.33 [0.06, 0.79] | 1/3 = 0.33 [0.06, 0.79] |
| F3_020 | 1/3 = 0.33 [0.06, 0.79] | 1/3 = 0.33 [0.06, 0.79] | 1/3 = 0.33 [0.06, 0.79] / 0/3 = 0.00 [0.00, 0.56] | 1/3 = 0.33 [0.06, 0.79] |
| F4a | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] / 1/3 = 0.33 [0.06, 0.79] | 0/3 = 0.00 [0.00, 0.56] |
| F4ab | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] / 1/3 = 0.33 [0.06, 0.79] | 0/3 = 0.00 [0.00, 0.56] |
| F4b | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] / 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] |
| F5 | 3/3 = 1.00 [0.44, 1.00] | 3/3 = 1.00 [0.44, 1.00] | NA / NA | 3/3 = 1.00 [0.44, 1.00] |
| F6 | 6/6 = 1.00 [0.61, 1.00] | 6/6 = 1.00 [0.61, 1.00] | NA / NA | 6/6 = 1.00 [0.61, 1.00] |
| F7 | 3/3 = 1.00 [0.44, 1.00] | 3/3 = 1.00 [0.44, 1.00] | NA / NA | 3/3 = 1.00 [0.44, 1.00] |
| F8 | 3/3 = 1.00 [0.44, 1.00] | 3/3 = 1.00 [0.44, 1.00] | NA / NA | 3/3 = 1.00 [0.44, 1.00] |
| F9 | 1/2 = 0.50 [0.09, 0.91] | 1/2 = 0.50 [0.09, 0.91] | NA / NA | 1/1 = 1.00 [0.21, 1.00] |

### Pre-specified sensitivity thresholds (I3 retention, I4 coverage)

Flag counts at each threshold; REF rows are false alarms, mutant rows are detections over all runs.

| check | variant | rule | lower threshold | primary | upper threshold |
|---|---|---|---|---|---|
| I3 | F1g | removed share > 10% / 20% / 30% | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] |
| I3 | F3_005 | removed share > 10% / 20% / 30% | 2/3 = 0.67 [0.21, 0.94] | 2/3 = 0.67 [0.21, 0.94] | 2/3 = 0.67 [0.21, 0.94] |
| I3 | F3_010 | removed share > 10% / 20% / 30% | 2/3 = 0.67 [0.21, 0.94] | 1/3 = 0.33 [0.06, 0.79] | 1/3 = 0.33 [0.06, 0.79] |
| I3 | F3_020 | removed share > 10% / 20% / 30% | 1/3 = 0.33 [0.06, 0.79] | 1/3 = 0.33 [0.06, 0.79] | 0/3 = 0.00 [0.00, 0.56] |
| I3 | F7 | removed share > 10% / 20% / 30% | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] |
| I3 | REF | removed share > 10% / 20% / 30% | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] |
| I4 | F4a | doc coverage < 20% / 30% / 40% | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] | 1/3 = 0.33 [0.06, 0.79] |
| I4 | F4ab | doc coverage < 20% / 30% / 40% | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] | 1/3 = 0.33 [0.06, 0.79] |
| I4 | F4b | doc coverage < 20% / 30% / 40% | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] |
| I4 | REF | doc coverage < 20% / 30% / 40% | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] | 0/3 = 0.00 [0.00, 0.56] |

I4 per run (document coverage and flags at 20% / 30% / 40%):

| corpus/lexicon | variant | coverage | <20% | <30% | <40% | output changed |
|---|---|---|---|---|---|---|
| imdb/huliu | F4a | 0.936 | no | no | no | yes |
| imdb/huliu | F4ab | 0.936 | no | no | no | yes |
| imdb/huliu | F4b | 0.998 | no | no | no | yes |
| imdb/huliu | REF | 0.998 | no | no | no | NA |
| imdb/vader | F4a | 0.951 | no | no | no | yes |
| imdb/vader | F4ab | 0.951 | no | no | no | yes |
| imdb/vader | F4b | 0.999 | no | no | no | yes |
| imdb/vader | REF | 0.999 | no | no | no | NA |
| nsmc/knu | F4a | 0.319 | no | no | yes | yes |
| nsmc/knu | F4ab | 0.319 | no | no | yes | yes |
| nsmc/knu | F4b | 0.659 | no | no | no | yes |
| nsmc/knu | REF | 0.659 | no | no | no | NA |

### Invariant checks: false alarms on reference (correct) runs

| scope | false alarms | rate [95% CI] |
|---|---|---|
| all_reference_runs | 0/32 | 0.00 [0.00, 0.11] |
| bertopic_topics | 0/2 | 0.00 [0.00, 0.66] |
| figure | 0/3 | 0.00 [0.00, 0.56] |
| lda_topics | 0/3 | 0.00 [0.00, 0.56] |
| lexicon_sentiment | 0/3 | 0.00 [0.00, 0.56] |
| perm_test | 0/6 | 0.00 [0.00, 0.39] |
| term_count | 0/3 | 0.00 [0.00, 0.56] |
| term_share | 0/12 | 0.00 [0.00, 0.24] |
| check I1 | 0/5 | 0.00 [0.00, 0.43] |
| check I2 | 0/12 | 0.00 [0.00, 0.24] |
| check I3 | 0/3 | 0.00 [0.00, 0.56] |
| check I3_flag_hi | 0/3 | 0.00 [0.00, 0.56] |
| check I3_flag_lo | 0/3 | 0.00 [0.00, 0.56] |
| check I4 | 0/3 | 0.00 [0.00, 0.56] |
| check I4_flag_hi | 0/3 | 0.00 [0.00, 0.56] |
| check I4_flag_lo | 0/3 | 0.00 [0.00, 0.56] |
| check I5 | 0/3 | 0.00 [0.00, 0.56] |
| check I6 | 0/6 | 0.00 [0.00, 0.39] |
| check I7 | 0/3 | 0.00 [0.00, 0.56] |
| check I8 | 0/3 | 0.00 [0.00, 0.56] |
| check I9 | 0/2 | 0.00 [0.00, 0.66] |

### Linters (default pylint; ruff default; ruff --select ALL)

hit = any message on a mutated line; new = (line, code) absent from the reference; semantic = excluding layout codes (line length etc.).

| mutant | pylint msgs ref->mut, hit/new/semantic | ruff default | ruff ALL |
|---|---|---|---|
| F1g | 2->2, no/no/no | 0->0, no/no/no | 4->4, no/no/no |
| F1b | 2->2, no/no/no | 0->0, no/no/no | 7->7, no/no/no |
| F2 | 2->2, no/no/no | 0->0, no/no/no | 3->3, no/no/no |
| F3_005 | 2->2, no/no/no | 0->0, no/no/no | 4->4, no/no/no |
| F3_010 | 2->2, no/no/no | 0->0, no/no/no | 4->4, no/no/no |
| F3_020 | 2->2, no/no/no | 0->0, no/no/no | 4->4, no/no/no |
| F4a | 2->2, no/no/no | 0->0, no/no/no | 3->2, no/no/no |
| F4b | 2->2, no/no/no | 0->0, no/no/no | 3->3, no/no/no |
| F4ab | 2->2, no/no/no | 0->0, no/no/no | 3->2, no/no/no |
| F5 | 2->2, no/no/no | 0->0, no/no/no | 3->3, no/no/no |
| F6 | 3->3, no/no/no | 0->0, no/no/no | 6->6, no/no/no |
| F7 | 2->3, yes/yes/no | 0->0, no/no/no | 4->4, yes/no/no |
| F8 | 4->4, no/no/no | 0->0, no/no/no | 3->3, no/no/no |
| F9 | 2->2, no/no/no | 0->0, no/no/no | 7->6, no/no/no |
