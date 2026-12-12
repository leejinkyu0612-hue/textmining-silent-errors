# textmining-silent-errors

Replication package for a study of silent errors in text-mining analysis code: errors that run without an exception but change the reported results.

- **RQ1** (repository mining): how often do code patterns associated with silent errors occur in public Jupyter notebooks that do topic modelling, term counting or lexicon-based sentiment analysis?
- **RQ2** (fault injection): how much do nine injected silent faults (F1-F9) change the reported results on three public corpora?
- **RQ3** (detection): how many of the injected faults are caught by pre-specified contract checks (I1-I9) and by default linters?

The tag `v1.0-sqj-submission` corresponds to the submitted manuscript. The analysis plan in `plan/analysis_plan_v1.md` was committed (commit `0da6383`) before the main data collection and the main fault-injection runs, and is unchanged. Every later decision is logged with time and reason in `docs/deviations.md`.

## Layout

```
plan/analysis_plan_v1.md        pre-specified analysis plan (committed before the main runs)
docs/deviations.md              deviations and implementation decisions, with timestamps
rq1_mining/
  search_queries.md             the GitHub code-search queries (families q1-q7) and slicing rule
  code/collect.py               code search (sliced by size), deterministic stratified download
  code/detect.py                inclusion, normalised-code hashing, AST detectors D1-D10
  code/test_detect.py           synthetic positive/negative cases for every detector
  code/analyze.py               precision sample, summary metrics, tables
  code/rater_range_r1.py, revision_r*.py   post-hoc analyses requested in review (logged)
  code/run_main.ps1             launcher used for the main collection
  results/detector_rules.md     detector rules D1-D10 and the labelling rule
  results/labeling_instructions_rater1.md, labeling_instructions_rater2.md
  results/precision_labels.csv  rater 1 labels (157 instances, main); *_pilot.csv for the pilot
  rater2/rater2_labels.csv      rater 2 labels (blind to rater 1)
  rater2/detector_rules.md      the rules file given to rater 2 (identical to results/)
  results/notebook_flags.csv    per-notebook detector flags (3,130 unique notebooks, hashed ids)
  results/hashed_index.csv      hashed index of all sampled notebooks (no repository, owner or path)
  results/summary*.json, tables*.md, method_notes.md, rater_agreement_R1.*, rater_range_R1.json,
  results/revision_R1-R3.*      aggregate results and post-hoc analyses
rq2_rq3_injection/
  code/ref/*.py                 7 reference (correct) analysis scripts, one per analysis step
  code/make_mutants.py          fault specifications (exact text substitutions)
  code/mutants/                 14 mutants (F1-F9 and variants) + manifest.json
  code/mutants_sp/              6 alternative-implementation variants (sensitivity analysis)
  code/checks.py                contract checks I1-I9 (thresholds fixed at the top of the file)
  code/tests/test_reference.py  unit tests for the reference scripts
  code/common.py, prep_data.py  data access, sampling (seed 2026), tokenisation, caches
  code/run_grid.py              experiment grid (pilot and main), resumable, parallel
  code/lint.py                  pylint and ruff on references and mutants
  code/analyze.py, tables.py, figdata.py, method_notes.py, r1_*.py, r2_*.py, r3_analyses.py
  code/requirements_lock.txt    pinned package versions
  code/run_main.ps1             launcher for the main run
  data/samples/meta_*.json      sample sizes per corpus (the samples themselves are not redistributed)
  results/experiment_manifest.csv   one row per run of the main grid
  results/summary.json, per_run.csv, tables.md, lint.json, env.txt, method_notes.md
  results/pilot_*               pilot results (n = 1,000)
  results/figdata/, r1/, r2/, r3/, revision_R*.*   figure data and post-hoc analyses
figures/
  make_figures.py               draws the manuscript figures from figures/data/
  data/                         copies of the aggregate files the figures read
```

## Notebook identifiers and what is not published

The mined notebooks are public GitHub files, but their contents, repository names, owners, paths and URLs are not published. `detect.py` gives each notebook an id (the first 16 hex characters of a SHA-256 over repository, path and blob). Before publication every notebook id was replaced by a **salted** SHA-256 hash (16 hex characters), and every labelled-instance id by a salted hash (12 hex characters). The same mapping is used in all files, so labels, flags, the hashed index and both raters' labels can be joined. The salt is not part of this repository.

Not included in this repository:

- downloaded notebook contents, code excerpts from notebooks (the blinded instance file given to rater 2 and the example excerpts of the R1 revision), raw GitHub API responses and search hits;
- the corpora, lexicons and NLTK data, the drawn samples, model and embedding caches;
- per-run raw output files and run logs of the fault-injection grid (they are regenerated by `run_grid.py`; `results/experiment_manifest.csv`, `per_run.csv` and `summary.json` hold the results).

## Software

- RQ1: Python 3.11.9, standard library only. GitHub access through an authenticated `gh` CLI.
- RQ2/RQ3 and figures: Python 3.11.9, CPU only. Key versions: numpy 1.26.4, scipy 1.17.1, pandas 3.0.6, scikit-learn 1.9.1, gensim 4.4.0, bertopic 0.17.4, sentence-transformers 6.3.0, transformers 5.27.1, torch 2.15.0+cpu, umap-learn 0.5.12, hdbscan 0.8.44, kiwipiepy 0.25.1, nltk 3.10.4, matplotlib 3.11.2, matplotlib-inline 0.2.2, ipython 9.19.1, pylint 4.2.0, ruff 0.17.7. The full list is in `rq2_rq3_injection/code/requirements_lock.txt` and `rq2_rq3_injection/results/env.txt`.
- Runs were made on Windows 11 (Intel i5-13600K, 20 logical CPUs, 32 GB RAM).

## How to reproduce

Install the pinned environment:

```
python -m venv .venv
.venv\Scripts\activate            # or: source .venv/bin/activate
pip install -r rq2_rq3_injection/code/requirements_lock.txt
```

**RQ2/RQ3 (fault injection).** Put the raw data into `rq2_rq3_injection/data/` as described in `rq2_rq3_injection/data/README.md`, then run from `rq2_rq3_injection/code/`:

```
python -m pytest tests -q          # unit tests for the reference scripts
python prep_data.py --n 5000 --embed
python make_mutants.py
python lint.py
python run_grid.py --stage main --workers 12 --threads 1
python analyze.py --stage main     # -> results/summary.json, per_run.csv, tables.md
```

`run_main.ps1` runs the same steps in one go. The grid has 306 runs and took about 20-30 minutes with 12 workers. Samples are drawn with seed 2026 and all model seeds are fixed in `run_grid.py`.

**RQ1 (mining).** From `rq1_mining/`:

```
python code/test_detect.py         # should end with FAILS: 0
python code/collect.py search --mode full --max-hits-per-family 3000
python code/collect.py download --tag main --per-family 572 --workers 8 --exclude-tag pilot
python code/detect.py --tag main
python code/analyze.py sample --tag main
python code/analyze.py summarize --tag main
python code/analyze.py report --tag main
```

The search needs an authenticated `gh` CLI. GitHub's code-search index changes over time, so a new search will not return the same notebooks; the published labels and flags are the record of the sample used. The detectors (`detect.py`) and the tests can be run on any notebook.

**Figures.** `python figures/make_figures.py --v4` reads `figures/data/` and writes the figures to `figures/figures_v4/`.

## Data sources and licences

The corpora and lexicons are available from their original sources and are not redistributed here.

| Resource | Use | Licence / terms |
|---|---|---|
| 20 Newsgroups (all 18,846 posts; via `sklearn.datasets.fetch_20newsgroups`) | English topic models, term shares, counts, permutation test | CC BY 4.0 (UCI Machine Learning Repository) |
| NSMC, Naver sentiment movie corpus v1.0, `ratings_test.txt` (https://github.com/e9t/nsmc) | Korean corpus with gold sentiment labels | CC0 1.0 |
| IMDB Large Movie Review Dataset v1.0, test set (https://ai.stanford.edu/~amaas/data/sentiment/) | English corpus with gold sentiment labels | Research use; cite Maas et al. (2011). Not redistributed. |
| KNU Korean sentiment lexicon, `SentiWord_Dict.txt` (https://github.com/park1200656/KnuSentiLex) | Korean lexicon | No licence stated; not redistributed. Cite the authors' repository. |
| VADER lexicon (https://github.com/cjhutto/vaderSentiment; via `nltk.download("vader_lexicon")`) | English lexicon | MIT. Cite Hutto & Gilbert (2014). |
| Hu & Liu opinion lexicon (via NLTK, `nltk.download("opinion_lexicon")`) | English lexicon | Obtained through NLTK data. Cite Hu & Liu (2004). |
| NLTK averaged perceptron tagger (eng) | English POS tags | Distributed with NLTK data. |
| sentence-transformers `all-MiniLM-L6-v2`, `paraphrase-multilingual-MiniLM-L12-v2` | BERTopic embeddings | Apache 2.0 (model cards). |

RQ1 analyses public GitHub notebooks in aggregate only. No notebook content, repository name, owner or path is published.

## Licence

The code in this repository is released under the MIT License (see `LICENSE`). The data sources above keep their own licences.
