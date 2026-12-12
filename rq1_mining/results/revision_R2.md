# Revision R2: post-hoc analyses for RQ1 (repository mining)

All analyses here are **post-hoc (review R2)** and were run on 2026-12-12 on the frozen main data (N = 3,130 unique notebooks). They are logged in `docs/deviations.md`. Detectors, sample and labels are unchanged. Percentages are rounded once, half-up, at 2 decimals. Code: `code/revision_r2.py`; machine-readable output: `revision_R2.json`.

Integrity check: every unique notebook was re-parsed with `detect.py`; re-detection reproduced the stored per-detector flags, parse mode and Hangul-data flag for 3130 of 3130 notebooks.

## 1. Detector eligibility (exploratory)

Each denominator is a notebook-level applicability rule computed from the same AST parse that `detect.py` uses (concatenated parse, or per-cell fallback). The rules were written after the main results and were not pre-specified. "Share among eligible" = flagged and eligible / eligible, with a Wilson 95% CI. "Flagged outside" counts flagged notebooks the rule does not cover; it is 0 when the rule contains the detector precondition.

| Detector | Eligible n (% of 3,130) | Flagged (all) | Flagged among eligible | Flagged outside | Share among eligible % [Wilson 95% CI] | Denominator reliable? |
|---|---:|---:|---:|---:|---|---|
| D1 | 357 (11.41) | 0 | 0 | 0 | 0.00 [0.00, 1.06] | Partly reliable |
| D2 | 39 (1.25) | 21 | 21 | 0 | 53.85 [38.57, 68.43] | Approximate |
| D3 | 852 (27.22) | 88 | 88 | 0 | 10.33 [8.46, 12.55] | Reliable (explicit calls) |
| D4 | 358 (11.44) | 10 | 10 | 0 | 2.79 [1.52, 5.06] | Approximate |
| D5 | 1042 (33.29) | 178 | 178 | 0 | 17.08 [14.92, 19.49] | Not reliable as a narrow denominator |
| D6 | 2 (0.06) | 0 | 0 | 0 | 0.00 [0.00, 65.76] | Approximate |
| D7 | 610 (19.49) | 9 | 9 | 0 | 1.48 [0.78, 2.78] | Reliable (explicit calls) |
| D8 | 146 (4.66) | 7 | 7 | 0 | 4.79 [2.34, 9.57] | Reliable (explicit calls) |
| D9 | 10 (0.32) | 1 | 1 | 0 | 10.00 [1.79, 40.42] | Reliable for the libraries listed; embedding through other APIs (e |
| D10 | 3130 (100.00) | 130 | 130 | 0 | 4.15 [3.51, 4.91] | Trivial (all notebooks) |

Rules and caveats:

- **D1**: calls `.get_topic` / `.show_topic` / `.get_topic_terms` (any arguments), or subscripts the result of `get_document_topics(...)` (the APIs D1 covers). Partly reliable. It covers the APIs D1 inspects. Off-by-one indexing of plain topic-word lists (e.g. `topic_words[tid - 1]`) is outside D1 and cannot be told apart from ordinary list indexing, so that part of the applicable population has no reliable denominator. Alternative denominator (any `get_document_topics` call counted): 0/502 = 0.00% [0.00, 0.76].
- **D2**: a division (`/`, `//`, `/=`, `divide/div/truediv`) whose denominator is a sum over the output of any CountVectorizer/TfidfVectorizer, traced with the D2 data flow but without requiring `max_features`. Approximate. A name-based flow without types; it also catches non-term sums (e.g. confusion matrices), the same reason D2 had 0/30 TP. Alternative denominator (any CountVectorizer/TfidfVectorizer call): 21/1598 = 1.31% [0.86, 2.00].
- **D3**: calls `filter_extremes` (any arguments; gensim applies `no_above=0.5` by default) or passes an explicit `max_df` to CountVectorizer/TfidfVectorizer. Reliable (explicit calls).
- **D4**: the D4 gate (a sentiment-lexicon term such as opinion_lexicon, SentiWord, SentiLex, KNU, AFINN, "lexicon", positive_words in code) AND a user-written lookup: `.get(key, <number>)` or a membership test (`in` / `not in`) inside a loop or comprehension. Approximate. The lookup test is broad (membership tests in loops are common) and relies on the D4 lexicon gate; a lexicon read from a file under a neutral name is missed. Alternative denominator (D4 gate only): 10/546 = 1.83% [1.00, 3.34].
- **D5**: a term matching or counting operation: `.count(x)` with a non-trivial argument, `.str.contains` / `.str.count`, or `x in y` (non-trivial `x`) inside a counting context (comprehension, lambda, if-inside-for, or sum/len/mean/count/value_counts/apply/map). Not reliable as a narrow denominator. Whether the right-hand side is raw text or a token list needs types, which the AST does not give; the broad rule includes token-list membership and is close to an upper bound. Alternative denominator (`.count` / `.str.contains` / `.str.count` only): 61/185 = 32.97% [26.61, 40.03].
- **D6**: `permutation` / `shuffle` / `permuted` / `sample(frac=...)` called inside a loop or comprehension, AND a p-value cue (`p_val`, `pval`, `p-value`, `pvalue`) in code. Approximate. Small n; loop-based resampling without a p-value cue or with a renamed variable is missed. Alternative denominator (permutation in a loop, no p-value cue required): 0/19 = 0.00% [0.00, 16.82].
- **D7**: calls `print_topics` / `print_topic` / `show_topics` (except `show_topics(formatted=False)`), i.e. produces the formatted topic strings D7 looks for. Reliable (explicit calls).
- **D8**: calls `savefig` on `plt` / `pyplot` / `matplotlib.pyplot` / `pylab` (D8 is pyplot-only). Reliable (explicit calls). Alternative denominator (any `.savefig`): 7/168 = 4.17% [2.03, 8.35].
- **D9**: Hangul text data (the D9 rule: ≥10 Hangul characters in code string literals plus outputs) AND use of a sentence-embedding library: imports or calls of sentence_transformers/SentenceTransformer, bertopic/BERTopic, keybert/KeyBERT, top2vec/Top2Vec, or a sentence-transformers model-name string. Reliable for the libraries listed; embedding through other APIs (e.g. a transformers pipeline) is not counted.
- **D10**: all included notebooks (any code can swallow errors). Secondary: notebooks with at least one `except` handler. Trivial (all notebooks). Alternative denominator (notebooks with any `except` handler): 130/607 = 21.42% [18.34, 24.85].

D3 components: 459 notebooks call `filter_extremes`, 433 pass an explicit `max_df`. D2 precondition (a vectorizer with `max_features` set): 780 notebooks.

## 2. Precision sampling unit and inclusion-probability weighting

Precision was sampled at the instance level: a simple random sample of 30 instances without replacement from all flagged instances of a detector in unique notebooks (`analyze.py sample`, seed 2026). A flagged notebook with k instances therefore enters the labelled set with probability π = 1 − C(N_inst − k, 30) / C(N_inst, 30) (exact hypergeometric), so notebooks with many instances are over-represented. Sensitivity check: the notebook-level precision is reweighted by 1/π (Hájek ratio estimator: Σ w·y / Σ w over labelled notebooks, y = notebook has ≥1 TP-labelled instance). The weighted adjusted share = share × weighted precision. Its interval uses the same Monte Carlo as section 3 of R1 (100,000 draws, seed 2026), with the precision Beta built from Kish effective counts (n_eff = (Σw)² / Σw²). This is an approximation. D4, D7, D8 and D9 were labelled in full (census), so weighting does not apply. D2 is included for completeness.

| Detector | Instances | Flagged notebooks | Instances per flagged notebook (k: notebooks) | Notebooks with >1 | Labelled notebooks (by k) | π range |
|---|---:|---:|---|---:|---|---|
| D2 | 35 | 21 | 1: 14, 2: 4, 4: 2, 5: 1 | 7 | 20 (k=1: 13, k=2: 4, k=4: 2, k=5: 1) | 0.857–1.000 |
| D3 | 93 | 88 | 1: 83, 2: 5 | 5 | 30 (k=1: 28, k=2: 2) | 0.323–0.543 |
| D5 | 458 | 178 | 1: 87, 2: 52, 3: 15, 4: 3, 5: 3, 6: 8, 7: 3, 8: 1, 10: 1, 11: 1, 12: 1, 16: 1, 17: 1, 52: 1 | 91 | 24 (k=1: 2, k=2: 12, k=3: 2, k=6: 5, k=10: 1, k=12: 1, k=52: 1) | 0.066–0.976 |
| D10 | 214 | 130 | 1: 85, 2: 22, 3: 15, 4: 5, 5: 2, 10: 1 | 45 | 30 (k=1: 16, k=2: 7, k=3: 3, k=4: 3, k=10: 1) | 0.140–0.787 |

| Detector | Scheme | NB precision unweighted % (t/m) | NB precision weighted % | Diff (pp) | Kish n_eff | Adjusted share unweighted % [MC 95%] | Adjusted share weighted % [MC 95%] | Weighted point inside unweighted CI |
|---|---|---|---:|---:|---:|---|---|---|
| D2 | Rater 1 | 0.00 (0/20) | 0.00 | +0.00 | 19.9 | 0.00 [0.00, 0.08] | 0.00 [0.00, 0.08] | yes |
| D2 | Rater 2 | 0.00 (0/20) | 0.00 | +0.00 | 19.9 | 0.00 [0.00, 0.08] | 0.00 [0.00, 0.08] | yes |
| D2 | Lower (both TP) | 0.00 (0/20) | 0.00 | +0.00 | 19.9 | 0.00 [0.00, 0.08] | 0.00 [0.00, 0.08] | yes |
| D2 | Upper (either TP) | 0.00 (0/20) | 0.00 | +0.00 | 19.9 | 0.00 [0.00, 0.08] | 0.00 [0.00, 0.08] | yes |
| D3 | Rater 1 | 96.67 (29/30) | 96.57 | -0.09 | 29.7 | 2.72 [2.13, 3.30] | 2.72 [2.12, 3.30] | yes |
| D3 | Rater 2 | 3.33 (1/30) | 3.43 | +0.09 | 29.7 | 0.09 [0.01, 0.41] | 0.10 [0.01, 0.42] | yes |
| D3 | Lower (both TP) | 3.33 (1/30) | 3.43 | +0.09 | 29.7 | 0.09 [0.01, 0.41] | 0.10 [0.01, 0.42] | yes |
| D3 | Upper (either TP) | 96.67 (29/30) | 96.57 | -0.09 | 29.7 | 2.72 [2.13, 3.30] | 2.72 [2.12, 3.30] | yes |
| D5 | Rater 1 | 62.50 (15/24) | 67.31 | +4.81 | 18.3 | 3.55 [2.36, 4.71] | 3.83 [2.48, 5.05] | yes |
| D5 | Rater 2 | 50.00 (12/24) | 49.30 | -0.70 | 18.3 | 2.84 [1.73, 4.05] | 2.80 [1.56, 4.15] | yes |
| D5 | Lower (both TP) | 45.83 (11/24) | 48.64 | +2.81 | 18.3 | 2.61 [1.53, 3.83] | 2.77 [1.53, 4.12] | yes |
| D5 | Upper (either TP) | 66.67 (16/24) | 67.97 | +1.30 | 18.3 | 3.79 [2.59, 4.92] | 3.87 [2.52, 5.08] | yes |
| D10 | Rater 1 | 40.00 (12/30) | 41.33 | +1.33 | 25.8 | 1.66 [0.98, 2.49] | 1.72 [0.98, 2.61] | yes |
| D10 | Rater 2 | 53.33 (16/30) | 58.33 | +5.00 | 25.8 | 2.22 [1.44, 3.06] | 2.42 [1.58, 3.31] | yes |
| D10 | Lower (both TP) | 30.00 (9/30) | 33.54 | +3.54 | 25.8 | 1.25 [0.65, 2.04] | 1.39 [0.73, 2.26] | yes |
| D10 | Upper (either TP) | 63.33 (19/30) | 66.13 | +2.79 | 25.8 | 2.63 [1.82, 3.47] | 2.75 [1.88, 3.61] | yes |

Criterion for a material difference: the weighted adjusted share (at the displayed 2 decimals) falls outside the unweighted 95% interval. Result: no scheme meets it; the largest absolute change in notebook-level precision is 5.00 percentage points.

## 3. Download identifier

From `code/collect.py` (`fetch`): each code-search hit carries the file path, the git **blob SHA** of the matched file (`sha`) and an `html_url` of the form `github.com/<owner>/<repo>/blob/<ref>/<path>`. In all 3696 of 3696 downloaded files the `<ref>` was a 40-hex commit SHA. Step 1 requests `raw.githubusercontent.com/<owner>/<repo>/<ref>/<path>`, i.e. the file at the commit named in the search hit. Step 2 computes the git blob SHA-1 of the downloaded bytes (`sha1("blob <len>\0" + bytes)`) and compares it with the blob SHA from the hit. Step 3: if step 1 failed or the hash differed, the file is fetched by blob SHA through `GET /repos/<owner>/<repo>/git/blobs/<sha>` (content-addressed). The file is stored under its blob SHA; the hashed notebook id is derived from repository, path and blob SHA.

Outcome: 2818 files came from the commit-pinned raw URL with a matching hash, and 878 were fetched by blob SHA through the API (among the 3130 unique notebooks: 2373 raw, 757 blob API). The log records no hash mismatch (0 records). Re-hashing the stored files now gives 3696 of 3696 matching their blob SHA. The log does not record why step 1 was not used for the 878 files (HTTP error or different bytes). Downloads ran 2026-12-12T02:06:46Z to 2026-12-12T03:05:43Z (UTC).

Suggested wording: "Each notebook was retrieved as the exact file version indexed by the code search. We requested the file at the commit referenced in the search hit, or, if that failed, by its git blob SHA through the GitHub API, and verified that the git blob SHA-1 of the downloaded bytes equalled the blob SHA reported by the search (3696/3696)." Avoid saying that every file was downloaded "at the commit of the hit": some were retrieved by blob SHA. Because the blob SHA is a content hash, both routes yield identical bytes.

## 4. Korean-text notebooks that use a sentence-embedding model

Of the 105 notebooks with Hangul text data (the D9 rule), 10 (9.52% [5.26, 16.65]) also use a sentence-embedding library (the D9 eligibility rule in section 1). By library (not exclusive): sentence_transformers: 7, bertopic: 9, keybert: 0, top2vec: 0, model_name_string: 3. D9 flags 1 of these 10 (D9 among all Hangul-data notebooks: 1/105). Across all 3130 notebooks, 426 use one of these libraries.

Descriptive, not a detector change: 9 of the eligible notebooks construct BERTopic. In 0 of them every BERTopic call passes neither `embedding_model` nor `language`, 8 pass `embedding_model`, and 1 call fit/fit_transform with a second argument or `embeddings=` (precomputed embeddings). `language` values seen: {"'ko'": 1, None: 7, "'multilingual'": 2} (None = not passed). Model-name strings in the code cells of the eligible notebooks, comments included (number of notebooks): {'KeyBERT': 1, 'all-MiniLM-L6-v2': 2, 'hun3359/klue-bert-base-sentiment': 1, 'jhgan/ko-sroberta-multitask': 2, 'multilingual': 2, 'paraphrase-multilingual-MiniLM-L12-v2': 1, 'paraphrase-multilingual-mpnet-base-v2': 1, 'sentence-transformers/xlm-r-100langs-bert-base-nli-stsb-mean-tokens': 2, 'snunlp/KR-SBERT-V40K-klueNLI-augSTS': 2, 'xlm-r-bert-base-nli-stsb-mean-tokens': 1}. Checked by hand: of the two notebooks with all-MiniLM-L6-v2, one uses it (the D9 flag) and one names it only in a commented-out line; a third notebook mentions it in a comment without quotes and uses a multilingual model. In 0 notebooks BERTopic would fall back to its default English model without naming it. Whether the named models suit Korean text was not labelled beyond D9.

