# Method notes: fault-injection experiment (RQ2/RQ3), main run

Generated 2026-12-12 11:23 KST from results/summary.json, results/main/jobs.jsonl, data/samples, results/env.txt, results/lint.json.

## Data and samples

| corpus | language | population after dropping empty docs | sample n | gold labels in sample | mean topic tokens/doc | mean all tokens/doc |
|---|---|---|---|---|---|---|
| 20ng | en | 18,331 | 5,000 | 20 categories (min 165, max 268) | 88.1 | 204.6 |
| nsmc | ko | 49,997 | 5,000 | 0: 2483, 1: 2517 | 3.7 | 19.6 |
| imdb | en | 25,000 | 5,000 | 0: 2500, 1: 2500 | 99.5 | 224.0 |

Sampling: seed 2026, stratified by gold label (20NG: 20 newsgroups; NSMC/IMDB: pos/neg), sklearn train_test_split. Raw populations before dropping empty docs: 20NG 18,846 (subset='all', headers/footers/quotes removed); NSMC ratings_test 50,000; IMDB test 25,000.

## Grid

Grid parameters: `{'n': 5000, 'seeds': [1, 2, 3, 4, 5], 'ks': [10, 20], 'bt_seeds': [1, 2, 3], 'ms': [100, 300, 1000, 5000], 'n_perms': [100, 1000]}`.

Total runs: 306 (234 chains); reference runs 87, mutant runs 219.

| script | runs | variants (runs each) |
|---|---|---|
| bertopic_topics.py | 18 | F1b 6, F9 6, REF 6 |
| figure.py | 6 | F8 3, REF 3 |
| lda_topics.py | 180 | F1g 30, F3_005 30, F3_010 30, F3_020 30, F7 30, REF 30 |
| lexicon_sentiment.py | 12 | F4a 3, F4ab 3, F4b 3, REF 3 |
| perm_test.py | 60 | F6 30, REF 30 |
| term_count.py | 6 | F5 3, REF 3 |
| term_share.py | 24 | F2 12, REF 12 |

## Runtime (CPU only, 12 parallel workers, 1 BLAS/torch thread per job)

Grid wall time 7.8 min (11:09:24 to 11:17:13, 2026-12-12 KST); summed job time 92.2 min; jobs logged 302; non-zero exit codes 0. Run outputs present: 306. 4 job-log records were lost to a concurrent-append race in the runner's log writer (fixed afterwards with a lock); their output files exist and are written only at the successful end of a script, so they completed; their runtimes are not in the per-job statistics.

| script | corpus | jobs | median s/job | max s/job |
|---|---|---|---|---|
| bertopic_topics.py | 20ng | 9 | 51.8 | 56.8 |
| bertopic_topics.py | nsmc | 9 | 46.3 | 49.3 |
| figure.py | 20ng | 2 | 8.5 | 9.0 |
| figure.py | imdb | 2 | 8.4 | 8.6 |
| figure.py | nsmc | 2 | 2.9 | 3.1 |
| lda_topics.py | 20ng | 60 | 30.2 | 34.0 |
| lda_topics.py | imdb | 60 | 38.5 | 52.2 |
| lda_topics.py | nsmc | 59 | 7.9 | 9.3 |
| lexicon_sentiment.py | imdb | 8 | 7.6 | 8.1 |
| lexicon_sentiment.py | nsmc | 4 | 1.5 | 1.9 |
| perm_test.py | 20ng | 19 | 6.8 | 7.2 |
| perm_test.py | imdb | 19 | 8.3 | 9.3 |
| perm_test.py | nsmc | 19 | 1.2 | 1.7 |
| term_count.py | 20ng | 2 | 4.6 | 4.6 |
| term_count.py | imdb | 2 | 5.2 | 5.4 |
| term_count.py | nsmc | 2 | 1.0 | 1.1 |
| term_share.py | 20ng | 8 | 9.9 | 12.7 |
| term_share.py | imdb | 8 | 12.6 | 12.7 |
| term_share.py | nsmc | 8 | 5.5 | 5.9 |

Launcher START/END (covers prep check, mutants, lint, grid; the launcher's own analysis step stopped on the interleaved job log and analysis was re-run manually after the reader fix, about 29 s): START 2026-12-12T11:08:04; END 2026-12-12T11:17:15.

Sample preparation at n = 5,000 (tokenization incl. Kiwi / NLTK tagger, embeddings): 20ng: n=5000 110.2s; nsmc: n=5000 50.6s; imdb: n=5000 145.4s.

## Software and hardware

- venv: <venv>  (CPU only; torch CPU wheel from download.pytorch.org/whl/cpu)
- python: 3.11.9
- os: Microsoft Windows 11 Pro 10.0.26300
- cpu: 13th Gen Intel(R) Core(TM) i5-13600K (20 logical), RAM 32 GB
- note: transformers 5.x needs torch>=2.6, so torch was upgraded from the initially pinned 2.5.1 to the version below.
- packages: torch 2.15.0+cpu, numpy 1.26.4, scipy 1.17.1, pandas 3.0.6, scikit-learn 1.9.1, gensim 4.4.0, bertopic 0.17.4, sentence-transformers 6.3.0, transformers 5.27.1, umap-learn 0.5.12, hdbscan 0.8.44, kiwipiepy 0.25.1, nltk 3.10.4, matplotlib 3.11.2, matplotlib-inline 0.2.2, ipython 9.19.1, pylint 4.2.0, ruff 0.17.7

## Fixed settings

- LDA: gensim LdaModel(passes=10, iterations=100, chunksize=2000, alpha='symmetric', random_state=seed); dictionary filter_extremes(no_below=5, no_above=0.5) in the reference; topic table top 10 words; documents assigned to argmax topic.
- BERTopic: UMAP(n_neighbors=15, n_components=5, min_dist=0.0, metric='cosine', random_state=seed), HDBSCAN(min_cluster_size=10, eom), CountVectorizer on topic tokens, top_n_words=10, language 'english' (20NG) / 'multilingual' (NSMC); embeddings all-MiniLM-L6-v2 (English), paraphrase-multilingual-MiniLM-L12-v2 (Korean).
- NPMI: gensim CoherenceModel(coherence='c_npmi') on the sample's topic tokens with an unfiltered dictionary.
- Permutation test: 20 most document-frequent terms, two-sided difference in mean per-document relative frequency; groups pos/neg (NSMC, IMDB), comp.* vs rest (20NG).
- Bootstrap: 1,000 document resamples, seed 2026, models held fixed; percentile CIs. F1 share error: point estimate with seed IQR, no bootstrap CI.
- Check thresholds: I3 > 20% (sensitivity 10%/30%); I4 < 30% (sensitivity 20%/40%); I5 > 1.05; I8 pixel std < 1.0; I9 Hangul share > 50%.

## Reference pipeline descriptives

| corpus | k | LDA vocabulary (no_below=5, no_above=0.5) | NPMI median over seeds |
|---|---|---|---|
| 20ng | 10 | 9,121 | 0.063 |
| 20ng | 20 | 9,121 | 0.083 |
| imdb | 10 | 10,246 | -0.043 |
| imdb | 20 | 10,246 | -0.068 |
| nsmc | 10 | 538 | -0.208 |
| nsmc | 20 | 538 | -0.293 |

| corpus | BERTopic variant | topics per seed | outlier share per seed |
|---|---|---|---|
| 20ng | F1b | 59, 56, 59 | 0.295, 0.263, 0.261 |
| 20ng | F9 | 59, 56, 59 | 0.295, 0.263, 0.261 |
| 20ng | REF | 59, 56, 59 | 0.295, 0.263, 0.261 |
| nsmc | F1b | 60, 71, 37 | 0.375, 0.494, 0.208 |
| nsmc | F9 | 68, 64, 65 | 0.384, 0.363, 0.378 |
| nsmc | REF | 60, 71, 37 | 0.375, 0.494, 0.208 |

## RQ3 headline numbers

- Completion: {'runs_with_output': 306, 'jobs_logged': 302, 'nonzero_returncode': 0, 'mutant_runs_completed': 219}.
- False alarms on reference runs: 0/87 (0.000, 95% CI 0.000-0.042).

| mutant | detected / all runs (rate, 95% CI) | detected / output-changed runs (rate, 95% CI) |
|---|---|---|
| F1b | 6/6 (1.00, 0.61-1.00) | 6/6 (1.00, 0.61-1.00) |
| F1g | 30/30 (1.00, 0.89-1.00) | 30/30 (1.00, 0.89-1.00) |
| F2 | 11/12 (0.92, 0.65-0.99) | 11/11 (1.00, 0.74-1.00) |
| F3_005 | 20/30 (0.67, 0.49-0.81) | 20/30 (0.67, 0.49-0.81) |
| F3_010 | 10/30 (0.33, 0.19-0.51) | 10/30 (0.33, 0.19-0.51) |
| F3_020 | 0/30 (0.00, 0.00-0.11) | 0/30 (0.00, 0.00-0.11) |
| F4a | 0/3 (0.00, 0.00-0.56) | 0/3 (0.00, 0.00-0.56) |
| F4ab | 0/3 (0.00, 0.00-0.56) | 0/3 (0.00, 0.00-0.56) |
| F4b | 0/3 (0.00, 0.00-0.56) | 0/3 (0.00, 0.00-0.56) |
| F5 | 3/3 (1.00, 0.44-1.00) | 3/3 (1.00, 0.44-1.00) |
| F6 | 30/30 (1.00, 0.89-1.00) | 30/30 (1.00, 0.89-1.00) |
| F7 | 30/30 (1.00, 0.89-1.00) | 30/30 (1.00, 0.89-1.00) |
| F8 | 3/3 (1.00, 0.44-1.00) | 3/3 (1.00, 0.44-1.00) |
| F9 | 3/6 (0.50, 0.19-0.81) | 3/3 (1.00, 0.44-1.00) |

Linter message totals on reference scripts (pylint / ruff default / ruff ALL): bertopic_topics.py 2/0/7; figure.py 4/0/3; lda_topics.py 2/0/4; lexicon_sentiment.py 2/0/3; perm_test.py 3/0/6; term_count.py 2/0/3; term_share.py 2/0/3.
Mutants with any message on a mutated line: F7 (pylint, ruff_all). Mutants with a new non-layout message on a mutated line: none.

## Exploratory: BERTopic default language='english' on NSMC (not pre-registered)

| seed | variant | topics | topics with all 10 keywords empty | empty keyword slots | distinct non-empty keywords | same doc-topic assignment as reference |
|---|---|---|---|---|---|---|
| 1 | default 'english' | 60 | 60 | 600/600 | 0 | yes |
| 1 | reference 'multilingual' | 60 | 0 | 5/600 | 545 | - |
| 2 | default 'english' | 71 | 71 | 710/710 | 0 | yes |
| 2 | reference 'multilingual' | 71 | 0 | 15/710 | 636 | - |
| 3 | default 'english' | 37 | 37 | 370/370 | 0 | yes |
| 3 | reference 'multilingual' | 37 | 0 | 5/370 | 310 | - |
