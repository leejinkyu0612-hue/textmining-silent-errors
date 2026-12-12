"""Reference pipeline: bar chart of top terms saved to PNG. Mutation site: F8.

Runs with the Jupyter inline backend (matplotlib-inline), whose show() closes the
figure, so the script behaves like the notebook cell it is taken from.
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("module://matplotlib_inline.backend_inline")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import checks
import common

ap = argparse.ArgumentParser()
ap.add_argument("--corpus", required=True)
ap.add_argument("--n", type=int, required=True)
ap.add_argument("--out", required=True)
args = ap.parse_args()

docs = common.load_sample(args.corpus, args.n)
freq = Counter(t for d in docs for t in d["toks_topic"]).most_common(15)
png = str(Path(args.out).with_suffix(".png"))
Path(png).parent.mkdir(parents=True, exist_ok=True)

fig, ax = plt.subplots(figsize=(6, 4))
ax.barh([w for w, _ in freq][::-1], [c for _, c in freq][::-1], color="#4472c4")
ax.set_xlabel("frequency")
plt.tight_layout()
plt.show()
plt.savefig(png, dpi=100)

reported = {"png": png, "terms": freq}
chk = {"I8": checks.i8_nonblank(png)}
common.save_output(args.out, vars(args), reported, chk, {})
