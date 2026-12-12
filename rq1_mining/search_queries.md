# RQ1 search queries

GitHub REST code search, `extension:ipynb`, forks excluded. The queries are defined in `code/collect.py` (`QUERIES`).

| Family | Query id | Query |
|---|---|---|
| q1 | q1 | `LdaModel extension:ipynb` |
| q2 | q2 | `filter_extremes extension:ipynb` |
| q3 | q3 | `BERTopic extension:ipynb` |
| q4 | q4 | `"CountVectorizer" "max_features" extension:ipynb` |
| q5 | q5 | `"SentimentIntensityAnalyzer" extension:ipynb` |
| q6 | q6a | `opinion_lexicon extension:ipynb` |
| q6 | q6b | `SentiLex extension:ipynb` |
| q6 | q6c | `KNU SentiWord extension:ipynb` |
| q6 | q6d | `감성사전 extension:ipynb` (Korean for "sentiment lexicon") |
| q7 | q7 | `LatentDirichletAllocation extension:ipynb` |

REST code search returns no results for `OR` queries, so family q6 is the union of the four sub-queries q6a-q6d. A query is split into 12 size slices (bytes: 0-5k, 5-10k, 10-15k, 15-20k, 20-30k, 30-40k, 40-60k, 60-80k, 80-120k, 120-160k, 160-250k, 250-400k) only when its unsliced total is over 1,000. Each family gets at most 3,000 hits. The download sample takes up to 572 notebooks per family in the order of sha256("2026:" + blob SHA), excluding the 145 pilot notebooks.

Hit counts per query and slice are reported in `results/method_notes.md` and `results/revision_R3.json`; the sampling flow per family is in `results/revision_R1_sampling.csv`.