"""Generate fault mutants from the reference scripts by exact text substitution.

Each mutant is a copy of one reference script with a minimal edit (usually one line).
Writes code/mutants/<ID>.py and code/mutants/manifest.json (mutated line numbers).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent
REF = CODE / "ref"
OUT = CODE / "mutants"

MUTATIONS = [
    {"id": "F1g", "script": "lda_topics.py", "desc": "topic-id off-by-one (gensim analogue: "
     "keywords looked up at id-1; silent because Python wraps index -1)",
     "old": '        "keywords": topic_words[tid],',
     "new": '        "keywords": topic_words[tid - 1],'},
    {"id": "F1b", "script": "bertopic_topics.py", "desc": "topic-id off-by-one "
     "(BERTopic get_topic(id+1))",
     "old": "    words = topic_model.get_topic(tid)",
     "new": "    words = topic_model.get_topic(tid + 1)"},
    {"id": "F2", "script": "term_share.py", "desc": "share denominator = truncated "
     "vocabulary total (CountVectorizer max_features)",
     "old": "denominator = sum(len(t) for t in texts)",
     "new": "denominator = X.sum()"},
    {"id": "F3_005", "script": "lda_topics.py", "desc": "aggressive df filter no_above=0.05",
     "old": "dictionary.filter_extremes(no_below=5, no_above=0.5)",
     "new": "dictionary.filter_extremes(no_below=5, no_above=0.05)"},
    {"id": "F3_010", "script": "lda_topics.py", "desc": "aggressive df filter no_above=0.1",
     "old": "dictionary.filter_extremes(no_below=5, no_above=0.5)",
     "new": "dictionary.filter_extremes(no_below=5, no_above=0.1)"},
    {"id": "F3_020", "script": "lda_topics.py", "desc": "aggressive df filter no_above=0.2",
     "old": "dictionary.filter_extremes(no_below=5, no_above=0.5)",
     "new": "dictionary.filter_extremes(no_below=5, no_above=0.2)"},
    {"id": "F4a", "script": "lexicon_sentiment.py", "desc": "noun-only tokens looked up in "
     "lexicon (tokenizer/lexicon mismatch)",
     "old": 'CONTENT_TAGS = {"ko": ("NNG", "NNP", "VV", "VA", "XR", "MAG"), '
            '"en": ("NN", "JJ", "VB", "RB")}',
     "new": 'CONTENT_TAGS = {"ko": ("NNG", "NNP"), "en": ("NN",)}'},
    {"id": "F4b", "script": "lexicon_sentiment.py", "desc": "unmatched documents scored 0 "
     "instead of missing",
     "old": "    scores.append(float(np.mean(matched)) if matched else np.nan)",
     "new": "    scores.append(float(np.mean(matched)) if matched else 0.0)"},
    {"id": "F4ab", "script": "lexicon_sentiment.py", "desc": "F4a + F4b combined", "multi": [
        ['CONTENT_TAGS = {"ko": ("NNG", "NNP", "VV", "VA", "XR", "MAG"), '
         '"en": ("NN", "JJ", "VB", "RB")}',
         'CONTENT_TAGS = {"ko": ("NNG", "NNP"), "en": ("NN",)}'],
        ["    scores.append(float(np.mean(matched)) if matched else np.nan)",
         "    scores.append(float(np.mean(matched)) if matched else 0.0)"]]},
    {"id": "F5", "script": "term_count.py", "desc": "substring matching instead of token "
     "matching",
     "old": "    term_counts[term] = sum(doc.count(term) for doc in token_docs)",
     "new": "    term_counts[term] = sum(doc.count(term) for doc in raw_docs)"},
    {"id": "F6", "script": "perm_test.py", "desc": "permutation p-value without +1",
     "old": "pvalues = (exceed + 1) / (args.n_perm + 1)",
     "new": "pvalues = exceed / args.n_perm"},
    {"id": "F7", "script": "lda_topics.py", "desc": "weights parsed from print_topics strings "
     "(3-decimal rounding)",
     "old": "weights = {t: [(w, float(p)) for w, p in lda.show_topic(t, topn=10)] "
            "for t in range(args.k)}",
     "new": "weights = {t: [(x.split(\"*\")[1].strip().strip('\"'), float(x.split(\"*\")[0])) "
            "for x in s.split(\" + \")] for t, s in lda.print_topics(num_topics=args.k, "
            "num_words=10)}"},
    {"id": "F8", "script": "figure.py", "desc": "plt.show() before plt.savefig()",
     "old": "plt.savefig(png, dpi=100)\nplt.show()",
     "new": "plt.show()\nplt.savefig(png, dpi=100)"},
    {"id": "F9", "script": "bertopic_topics.py", "desc": "English-only embedding model for "
     "all corpora",
     "old": 'EMBED_MODEL = {"en": "all-MiniLM-L6-v2", '
            '"ko": "paraphrase-multilingual-MiniLM-L12-v2"}[lang]',
     "new": 'EMBED_MODEL = "all-MiniLM-L6-v2"'},
]


def changed_lines(src: str, dst: str) -> list[int]:
    a, b = src.splitlines(), dst.splitlines()
    if len(a) != len(b):
        raise RuntimeError("mutation changed line count")
    return [i + 1 for i, (x, y) in enumerate(zip(a, b)) if x != y]


def main():
    OUT.mkdir(exist_ok=True)
    manifest = {}
    for m in MUTATIONS:
        src = (REF / m["script"]).read_text(encoding="utf-8")
        pairs = m.get("multi") or [[m["old"], m["new"]]]
        dst = src
        for old, new in pairs:
            if dst.count(old) != 1:
                sys.exit(f"{m['id']}: pattern found {dst.count(old)} times: {old!r}")
            dst = dst.replace(old, new)
        lines = changed_lines(src, dst)
        (OUT / f"m_{m['id'].lower()}.py").write_text(dst, encoding="utf-8")
        manifest[m["id"]] = {"script": m["script"], "desc": m["desc"], "lines": lines}
        print(m["id"], m["script"], "lines", lines)
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False),
                                       encoding="utf-8")


if __name__ == "__main__":
    main()
