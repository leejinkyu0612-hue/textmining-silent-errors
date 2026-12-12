# Revision R3: post-hoc checks for RQ1 (repository mining)

All checks here are **post-hoc (review R3)**, run on 2026-12-12 on the frozen data, and logged in `docs/deviations.md`. Code: `code/revision_r3.py`; output: `revision_R3.json`. Nothing in the detectors, sample or labels changed.

## 1. Search completeness (GitHub code search, 1,000-result cap)

Procedure (`collect.py search`): for each query, page 1 of the unsliced query was requested. If its `total_count` was ≤ 1,000 the query was not sliced. Otherwise page 1 of each of the 12 `size:` ranges (bytes) was requested, and `total_count` was taken from that page. The API returns at most 1,000 results per query string, so a range with `total_count` > 1,000 is truncated. Pages were then fetched up to a budget of 3,000 hits per family, allocated across ranges in proportion to min(total, 1,000). Log: 251 requests, 0 errors, 0 with `incomplete_results = true`. `total_count` is approximate: it differed between pages of the same query and range in 22 of 94 query-range groups (largest relative difference 16.7%). The tables use the page-1 value.

Reported `total_count` per query and size range (bytes); **bold** = over 1,000 (truncated):

| Query | Family | Unsliced total | 0..4999 | 5000..9999 | 10000..14999 | 15000..19999 | 20000..29999 | 30000..39999 | 40000..59999 | 60000..79999 | 80000..119999 | 120000..159999 | 160000..249999 | 250000..399999 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| q1 | q1 | 8672 | 262 | 511 | 455 | 499 | 890 | 543 | 673 | 623 | 827 | 675 | **1164** | 938 |
| q2 | q2 | 3076 | 31 | 106 | 139 | 171 | 276 | 197 | 259 | 232 | 267 | 216 | 423 | 375 |
| q3 | q3 | 4004 | 180 | 279 | 306 | 245 | 406 | 359 | 582 | 379 | 413 | 362 | 600 | 540 |
| q4 | q4 | 36480 | 388 | **1576** | **1532** | **1692** | **3184** | **2544** | **3768** | **4816** | **4600** | **3232** | **4912** | **3000** |
| q5 | q5 | 16608 | 673 | **1212** | 988 | 884 | **1388** | 996 | **1454** | **1022** | **1660** | **1248** | **2288** | **1588** |
| q6a | q6 | 1930 | 5 | 46 | 17 | 15 | 156 | 219 | 316 | 260 | 264 | 186 | 312 | 190 |
| q6b | q6 | 107 | · | · | · | · | · | · | · | · | · | · | · | · |
| q6c | q6 | 136 | · | · | · | · | · | · | · | · | · | · | · | · |
| q6d | q6 | 105 | · | · | · | · | · | · | · | · | · | · | · | · |
| q7 | q7 | 8064 | 137 | 519 | 516 | 399 | 657 | 517 | 821 | 577 | 754 | 591 | **1098** | 789 |

(· = not sliced: the unsliced total was ≤ 1,000, so the unsliced query itself was used.)

| Family | Query-range cells | Cells over 1,000 | Reported total (sum) | Retrievable (Σ min(total, 1,000)) | Not retrievable because of the cap | Retrieved hits (budgeted pages) |
|---|---:|---:|---:|---:|---:|---:|
| q1 | 12 | 1 | 8060 | 7896 | 164 (2.0%) | 3600 |
| q2 | 12 | 0 | 2692 | 2692 | 0 (0.0%) | 2876 |
| q3 | 12 | 0 | 4651 | 4651 | 0 (0.0%) | 3577 |
| q4 | 12 | 11 | 35244 | 11388 | 23856 (67.7%) | 3600 |
| q5 | 12 | 8 | 15401 | 11541 | 3860 (25.1%) | 3600 |
| q6 | 15 | 0 | 2334 | 2334 | 0 (0.0%) | 2529 |
| q7 | 12 | 1 | 7375 | 7277 | 98 (1.3%) | 3900 |
| All | 87 | 21 | 75757 | 47779 | 27978 (36.9%) | 23682 |

Summary: 21 of 87 query-range cells exceeded 1,000 and were truncated. Of 75757 reported matches (sum over cells), 47779 were retrievable under the cap, so 27978 (36.9%) could not be retrieved because of it. By design the run then fetched only a budgeted part of the retrievable results: 23682 hit records (31.3% of the reported total; this count includes the unsliced page-1 probe of sliced queries). Hits within a range come in the API's ranking order, not as a random sample, and truncated ranges are covered only by their top-ranked 1,000. Reported totals per range overlap across queries (the same file can match several queries). The unsliced total of a sliced query is not equal to the sum of its range totals (see the first table), which is another sign that `total_count` is an estimate. In 19 query-range cells the pages actually returned more hits than the page-1 `total_count` (by 192 in total), so for those cells the reported total understates the matches; this is why q2 and q6 show more retrieved hits than their summed totals. Using the largest `total_count` seen on any page instead of page 1, 21 cells exceed 1,000.

## 2. Labelling instructions

Rater 1 (`results/labeling_instructions_rater1.md`): there was no separate prompt file for labelling. Rater 1 was the AI agent that built the pipeline, in the same working session. The instructions in effect were (a) item 5 of the research lead's task message for Phase A and the labelling sentences of the follow-up message, and (b) the written rule in `detector_rules.md` ("Precision labelling (step 5)" and the detector definitions). The file quotes all of these verbatim. Rater 1 was not blind: it wrote the detectors and could open any file. Cell context came from `precision_queue.jsonl` (full flagged cell) through `data/view_queue.py`.

Rater 2 (`results/labeling_instructions_rater2.md`): the instruction text supplied by the research lead, with model and runtime details.

## 3. Cross-repository code-cell reuse (38.8%)

Yes. It is `clone.share_notebooks_with_>=1_cross_repo_shared_cell` in `summary.json`, written by `analyze.py summarize`, and Table "Clone statistics" in `tables.md` shows it as 38.8% [37.1, 40.5]. Recomputed here: 1214/3130 = 38.79% (Wilson 95% CI 37.09 to 40.51).

Definition: among the 3,130 unique notebooks, the share with at least one non-trivial code cell whose normalized code also occurs in a unique notebook from a different repository. A non-trivial cell has normalized code (comments, blank lines and whitespace removed, IPython `%`/`!` lines blanked) of ≥ 40 characters, and cells are compared by sha256 of that code. Repository identity is a hash of the repository name. Exact-duplicate notebooks are collapsed first, so a copy of the same notebook does not count. 2298 distinct cell hashes occur in ≥ 2 repositories.

CI source: Wilson score interval (`analyze.wilson`, z = 1.959964) on k = 1214, n = 3130. It treats notebooks as independent. Shared status is not independent between notebooks (a shared cell links two notebooks), so the interval is optimistic. Caveat for wording: the figure counts any shared non-trivial cell, which can be boilerplate (imports, standard download or plotting cells; not checked), so it measures code-cell reuse, not reuse of flagged code. At the cell level, 12.7% of 59662 non-trivial cell instances are shared across repositories (also in `summary.json`).

