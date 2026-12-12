# Method notes for RQ1 (main)

## Search

GitHub REST code search (`/search/code`, legacy code-search index) via the authenticated `gh` CLI, 100 results per page, throttled to about 9 requests/min with backoff. 251 search requests were issued between 2026-12-12T01:13:05Z and 2026-12-12T01:55:21Z (UTC). Forks are excluded by the search index (0 fork hits observed).

| qid | family | query | reported total (unsliced) | sliced? | requests | hits returned | unique files |
|---|---|---|---:|---|---:|---:|---:|
| q1 | q1 | `LdaModel extension:ipynb` | 8672 | yes | 36 | 3600 | 2937 |
| q2 | q2 | `filter_extremes extension:ipynb` | 3076 | yes | 34 | 2876 | 2323 |
| q3 | q3 | `BERTopic extension:ipynb` | 4004 | yes | 36 | 3577 | 3253 |
| q4 | q4 | `"CountVectorizer" "max_features" extension:ipynb` | 36480 | yes | 36 | 3600 | 2995 |
| q5 | q5 | `"SentimentIntensityAnalyzer" extension:ipynb` | 16608 | yes | 36 | 3600 | 2890 |
| q6a | q6 | `opinion_lexicon extension:ipynb` | 1930 | yes | 28 | 2177 | 1821 |
| q6b | q6 | `SentiLex extension:ipynb` | 107 | no | 2 | 108 | 98 |
| q6c | q6 | `KNU SentiWord extension:ipynb` | 136 | no | 2 | 139 | 113 |
| q6d | q6 | `감성사전 extension:ipynb` | 105 | no | 2 | 105 | 96 |
| q7 | q7 | `LatentDirichletAllocation extension:ipynb` | 8064 | yes | 39 | 3900 | 3242 |

Size slices (bytes, `size:a..b`): 0..4999, 5000..9999, 10000..14999, 15000..19999, 20000..29999, 30000..39999, 40000..59999, 60000..79999, 80000..119999, 120000..159999, 160000..249999, 250000..399999. Slicing is applied when the unsliced total is > 1000. Main search: at most 3,000 hits per family; per-slice page counts proportional to min(slice total, 1000), at most 10 pages per slice.

Total hits: 23682; unique files (blob SHA): 18015.

## Sampling and download

Deterministic stratified sample: per family up to 572 notebooks taken in order of sha256('2026:' + blob sha) among that family's non-fork hits excluding the 145 pilot notebooks; a notebook counts for every family whose search returned it. Files fetched from raw.githubusercontent.com at the commit of the search hit (fallback: git blobs API), git-blob SHA-1 verified. Downloads ran 2026-12-12T02:06:46Z to 2026-12-12T03:05:43Z (UTC).

Selected notebooks: 3696 (per family: {'q1': 572, 'q2': 572, 'q3': 572, 'q4': 572, 'q5': 572, 'q6': 572, 'q7': 572}); download outcomes: {'raw': 2598, 'cached': 282, 'blob_api': 816}.

## Inclusion, deduplication, parsing

N searched (unique files in hits) = 18015; N downloaded = 3696; N included = 3157; N unique = 3130.

Exclusion reasons: {'included': 3157, 'no_target_use': 514, 'not_python': 6, 'invalid_json': 10, 'no_code': 9}.

Parsing: 2740 unique notebooks parsed as one concatenated module; 390 needed the per-cell fallback (390 had >= 1 cell that could not be parsed and was skipped). Parser: Python 3.11.9 `ast`; IPython `%`/`!` lines blanked.

Notebooks with Hangul text data: 105.

## Detection and precision

Rules: `detector_rules.md`; pre-main changes: `design_changes_before_main.md`. Precision: every flag labelled when a detector has < 30 flags, otherwise a random 30 (Python `random.Random(2026)`); labels TP/FP by an AI agent ("LLM-assisted inspection (agent)") against the written rule and the cell context.

Precision sample sizes: D1 0, D2 30, D3 30, D4 19, D5 30, D6 0, D7 9, D8 7, D9 2, D10 30. D7d (parsing of formatted topic strings without numeric conversion) is reported descriptively only.

Notes: (i) the search request count includes the 95 probe requests made during the pilot on the same day; the main search reused them (resumable log). (ii) Download outcome "cached" = the same blob was already fetched for another family in the same run; no download failed. (iii) Timeline (KST, UTC+9): pilot probe search 10:13-10:25; main search 10:35-10:55; main download/detection deliberately not started before 11:05 (analysis-plan commit window set by the research lead); main download 11:06-12:05; detection and precision sampling 12:05-12:07; precision labelling and summary afterwards on 2026-12-12. (iv) Year of last commit not collected.

Software: Python 3.11.9 standard library only (no third-party packages).
