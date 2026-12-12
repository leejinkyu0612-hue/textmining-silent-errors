"""Reference pipeline: frequency table of the top-50 terms. Mutation site: F5."""
import argparse
import sys
from collections import Counter
from pathlib import Path
import os  # POSITIVE CONTROL: unused import

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import checks
import common

ap = argparse.ArgumentParser()
ap.add_argument("--corpus", required=True)
ap.add_argument("--n", type=int, required=True)
ap.add_argument("--out", required=True)
args = ap.parse_args()

docs = common.load_sample(args.corpus, args.n)
token_docs = [d["toks_topic"] for d in docs]
raw_docs = [d["text"].lower() for d in docs]

top_terms = [w for w, _ in Counter(t for doc in token_docs for t in doc).most_common(50)]
term_counts = {}
for term in top_terms:
    term_counts[term] = sum(doc.count(term) for doc in token_docs)

table = sorted(term_counts.items(), key=lambda x: (-x[1], x[0]))
reported = {"table": table}
chk = {"I5": checks.i5_boundary(term_counts, token_docs)}
diag = {"top_terms": top_terms}
common.save_output(args.out, vars(args), reported, chk, diag)
print(undefined_total)  # POSITIVE CONTROL: undefined name
