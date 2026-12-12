"""Shared helpers for the fault-injection experiment (data access, caching, output).

The reference scripts in code/ref/ and the generated mutants in code/mutants/ import this
module unchanged; mutations are applied only to the analysis scripts themselves.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import zipfile
from pathlib import Path

import numpy as np

INJECT = Path(__file__).resolve().parents[1]
DATA = INJECT / "data"
CACHE = DATA / "cache"
SAMPLES = DATA / "samples"
RESULTS = INJECT / "results"
NLTK_DIR = DATA / "nltk_data"

os.environ.setdefault("HF_HOME", str(CACHE / "hf"))
os.environ.setdefault("NLTK_DATA", str(NLTK_DIR))
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

CORPUS_LANG = {"20ng": "en", "nsmc": "ko", "imdb": "en"}
SAMPLE_SEED = 2026
MULTILINGUAL_MODELS = {"paraphrase-multilingual-MiniLM-L12-v2"}


def load_sample(corpus: str, n: int) -> list[dict]:
    path = SAMPLES / f"{corpus}_n{n}.jsonl"
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh]


def binary_labels(corpus: str, docs: list[dict]) -> np.ndarray | None:
    """Gold binary label: 1 = positive review (NSMC/IMDB). 20NG: 1 = comp.* group."""
    if corpus in ("nsmc", "imdb"):
        return np.array([int(d["label"]) for d in docs])
    if corpus == "20ng":
        return np.array([int(str(d["label"]).startswith("comp.")) for d in docs])
    return None


def has_sentiment_gold(corpus: str) -> bool:
    return corpus in ("nsmc", "imdb")


# ---------------------------------------------------------------- lexicons
def load_lexicon(name: str) -> dict[str, float]:
    if name == "knu":
        lex = {}
        with open(DATA / "knu_SentiWord_Dict.txt", encoding="utf-8") as fh:
            for line in fh:
                parts = line.rstrip("\n").split("\t")
                if len(parts) >= 2 and parts[0].strip() and " " not in parts[0].strip():
                    try:
                        lex[parts[0].strip()] = float(parts[1])
                    except ValueError:
                        continue
        return lex
    if name == "vader":
        zpath = NLTK_DIR / "sentiment" / "vader_lexicon.zip"
        lex = {}
        with zipfile.ZipFile(zpath) as zf:
            with zf.open("vader_lexicon/vader_lexicon.txt") as fh:
                for raw in fh:
                    parts = raw.decode("utf-8").split("\t")
                    if len(parts) >= 2:
                        lex[parts[0].lower()] = float(parts[1])
        return lex
    if name == "huliu":
        import nltk  # noqa: PLC0415

        nltk.data.path.insert(0, str(NLTK_DIR))
        from nltk.corpus import opinion_lexicon  # noqa: PLC0415

        lex = {w: 1.0 for w in opinion_lexicon.positive()}
        lex.update({w: -1.0 for w in opinion_lexicon.negative()})
        return lex
    raise ValueError(name)


def lexicon_keys(form: str, tag: str, lang: str) -> list[str]:
    """Candidate lexicon keys for one token (Korean: Kiwi morpheme -> dictionary form)."""
    if lang == "en":
        return [form.lower()]
    if tag.startswith(("VV", "VA")):
        return [form + "다"]
    if tag.startswith("XR"):
        return [form, form + "하다"]
    return [form]


# ---------------------------------------------------------------- caching
def _hash(*parts) -> str:
    h = hashlib.sha1()
    for p in parts:
        h.update(repr(p).encode("utf-8"))
    return h.hexdigest()[:16]


def fit_lda(bow, dictionary, k: int, seed: int, corpus: str, n: int):
    """Fit (or load cached) gensim LDA. Cache key includes the dictionary contents."""
    from gensim.models import LdaModel  # noqa: PLC0415

    key = _hash(corpus, n, k, seed, sorted(dictionary.token2id.items()))
    path = CACHE / "lda" / f"{corpus}_n{n}_k{k}_s{seed}_{key}.model"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        try:
            return LdaModel.load(str(path))
        except Exception:  # noqa: BLE001  (corrupt cache from an interrupted job)
            pass
    lda = LdaModel(corpus=bow, id2word=dictionary, num_topics=k, random_state=seed,
                   passes=10, iterations=100, chunksize=2000, alpha="symmetric",
                   eval_every=None)
    tmp = path.with_suffix(f".tmp{os.getpid()}")
    lda.save(str(tmp))
    for f in tmp.parent.glob(tmp.name + "*"):
        f.replace(path.parent / f.name.replace(tmp.name, path.name))
    return lda


def embed(texts: list[str], model_name: str, corpus: str, n: int) -> np.ndarray:
    path = CACHE / "emb" / f"{corpus}_n{n}_{model_name}.npy"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return np.load(path)
    from sentence_transformers import SentenceTransformer  # noqa: PLC0415

    model = SentenceTransformer(f"sentence-transformers/{model_name}", device="cpu")
    emb = model.encode(texts, batch_size=64, show_progress_bar=False,
                       convert_to_numpy=True)
    np.save(path, emb)
    return emb


def npmi_coherence(topics: list[list[str]], texts: list[list[str]]) -> float:
    """Mean c_npmi over topics (gensim CoherenceModel, unfiltered dictionary of texts)."""
    from gensim.corpora import Dictionary  # noqa: PLC0415
    from gensim.models import CoherenceModel  # noqa: PLC0415

    dic = Dictionary(texts)
    topics = [[w for w in t if w in dic.token2id] for t in topics]
    topics = [t for t in topics if len(t) >= 2]
    if not topics:
        return float("nan")
    cm = CoherenceModel(topics=topics, texts=texts, dictionary=dic, coherence="c_npmi",
                        processes=1)
    vals = np.array(cm.get_coherence_per_topic(), dtype=float)
    return float(np.nanmean(vals))


# ---------------------------------------------------------------- output
def to_jsonable(obj):
    if isinstance(obj, dict):
        return {str(k): to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_jsonable(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return to_jsonable(obj.tolist())
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        f = float(obj)
        return None if np.isnan(f) else f
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    return obj


def save_output(out: str, config: dict, reported: dict, checks: dict, diagnostics: dict):
    payload = {"config": config, "reported": reported, "checks": checks,
               "diagnostics": diagnostics, "script": Path(sys.argv[0]).name}
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(to_jsonable(payload), fh, ensure_ascii=False)
    tmp.replace(path)
