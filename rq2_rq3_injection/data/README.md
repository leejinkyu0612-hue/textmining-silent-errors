# Data (not redistributed)

The corpora and lexicons are not part of this repository. Place them here before running `prep_data.py`:

| Path (relative to this folder) | Source |
|---|---|
| `nsmc_ratings_test.txt` | `ratings_test.txt` from https://github.com/e9t/nsmc (CC0 1.0) |
| `knu_SentiWord_Dict.txt` | `SentiWord_Dict.txt` from https://github.com/park1200656/KnuSentiLex |
| `aclImdb/test/pos/`, `aclImdb/test/neg/` | test set extracted from `aclImdb_v1.tar.gz`, https://ai.stanford.edu/~amaas/data/sentiment/ |

Fetched automatically on first use:

- 20 Newsgroups through `sklearn.datasets.fetch_20newsgroups(subset="all", remove=("headers", "footers", "quotes"))`, cached in `sklearn_data/`;
- NLTK resources (`vader_lexicon`, `opinion_lexicon`, `averaged_perceptron_tagger_eng`) in `nltk_data/`;
- sentence-transformers models in `cache/hf/`.

`prep_data.py --n 5000 --embed` draws the samples (seed 2026, stratified by gold label; empty documents dropped) into `samples/` and computes the embeddings. `samples/meta_n1000.json` and `samples/meta_n5000.json` record the population and sample size per corpus.

Preprocessing (identical for reference and mutants): English text is lowercased and tokenised with the regex `[a-z]+('[a-z]+)?` (IMDB `<br />` removed); topic tokens have length >= 3, no apostrophe, and are not in scikit-learn `ENGLISH_STOP_WORDS`; POS tags come from the NLTK averaged perceptron tagger. Korean text is split into morphemes with Kiwi (kiwipiepy); topic tokens are NNG/NNP with length >= 2, and lexicon lookup maps VV/VA stems and XR roots to their dictionary forms.