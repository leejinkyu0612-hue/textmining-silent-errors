"""Run reference and mutant scripts over the pre-specified grid (resumable).

Usage:
  python run_grid.py --stage pilot --workers 8
  python run_grid.py --stage main  --workers 12
Each job = one script run; jobs that share a fitted model are chained (run sequentially).
Outputs: results/<stage>/runs/<script>/<variant>__<cfg>.json and results/<stage>/jobs.jsonl
(returncode, seconds, stderr tail). Existing outputs are skipped, so re-running resumes.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

CODE = Path(__file__).resolve().parent
INJECT = CODE.parent

GRIDS = {
    "pilot": {"n": 1000, "seeds": [1], "ks": [10], "bt_seeds": [1], "ms": [100, 300, 1000, 5000],
              "n_perms": [100, 1000]},
    "main": {"n": 5000, "seeds": [1, 2, 3, 4, 5], "ks": [10, 20], "bt_seeds": [1, 2, 3],
             "ms": [100, 300, 1000, 5000], "n_perms": [100, 1000]},
}
LOG_LOCK = threading.Lock()
CORPORA = ["20ng", "nsmc", "imdb"]
LEXICA = [("nsmc", "knu"), ("imdb", "vader"), ("imdb", "huliu")]


def script_path(variant: str, script: str) -> Path:
    return CODE / "ref" / script if variant == "REF" else CODE / "mutants" / f"m_{variant.lower()}.py"


def build_chains(stage: str) -> list[list[dict]]:
    g = GRIDS[stage]
    n = g["n"]
    chains = []

    def job(script, variant, cfg):
        tag = "_".join(f"{k}{v}" for k, v in cfg.items())
        out = INJECT / "results" / stage / "runs" / script[:-3] / f"{variant}__{tag}.json"
        args = [f"--{k}={v}" for k, v in cfg.items()] + [f"--n={n}", f"--out={out}"]
        return {"script": script, "variant": variant, "cfg": cfg, "out": str(out),
                "cmd": [sys.executable, str(script_path(variant, script))] + args}

    for c in ("20ng", "nsmc"):  # BERTopic (heaviest first)
        for s in g["bt_seeds"]:
            chains.append([job("bertopic_topics.py", v, {"corpus": c, "seed": s})
                           for v in ("REF", "F1b", "F9")])
    for c in CORPORA:
        for k in g["ks"]:
            for s in g["seeds"]:
                chains.append([job("lda_topics.py", v, {"corpus": c, "k": k, "seed": s})
                               for v in ("REF", "F1g", "F7")])
                for v in ("F3_005", "F3_010", "F3_020"):
                    chains.append([job("lda_topics.py", v, {"corpus": c, "k": k, "seed": s})])
    small = []
    for c in CORPORA:
        for m in g["ms"]:
            small += [job("term_share.py", v, {"corpus": c, "m": m}) for v in ("REF", "F2")]
        small += [job("term_count.py", v, {"corpus": c}) for v in ("REF", "F5")]
        small += [job("figure.py", v, {"corpus": c}) for v in ("REF", "F8")]
        for p in g["n_perms"]:
            for s in g["seeds"]:
                small += [job("perm_test.py", v, {"corpus": c, "n_perm": p, "seed": s})
                          for v in ("REF", "F6")]
    for c, lex in LEXICA:
        small += [job("lexicon_sentiment.py", v, {"corpus": c, "lexicon": lex})
                  for v in ("REF", "F4a", "F4b", "F4ab")]
    chains += [[j] for j in small]
    return chains


def run_chain(chain, log_path, env):
    recs = []
    for j in chain:
        if Path(j["out"]).exists():
            continue
        t0 = time.time()
        p = subprocess.run(j["cmd"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=env, cwd=str(CODE))
        rec = {"script": j["script"], "variant": j["variant"], "cfg": j["cfg"],
               "out": j["out"], "returncode": p.returncode,
               "seconds": round(time.time() - t0, 1),
               "stderr_tail": p.stderr[-1500:] if p.returncode else "",
               "finished": time.strftime("%Y-%m-%dT%H:%M:%S")}
        with LOG_LOCK, open(log_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        recs.append(rec)
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=list(GRIDS), required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--threads", type=int, default=2, help="BLAS/torch threads per job")
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()
    chains = build_chains(args.stage)
    njobs = sum(len(c) for c in chains)
    todo = [c for c in chains if any(not Path(j["out"]).exists() for j in c)]
    print(f"{args.stage}: {njobs} jobs in {len(chains)} chains; {len(todo)} chains to run",
          flush=True)
    if args.dry:
        return
    env = dict(os.environ)
    for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS",
              "NUMBA_NUM_THREADS"):
        env[v] = str(args.threads)
    env["PYTHONIOENCODING"] = "utf-8"
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    log = INJECT / "results" / args.stage / "jobs.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    done = 0
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(run_chain, c, log, env) for c in todo]
        for f in as_completed(futs):
            for r in f.result():
                done += 1
                print(f"[{time.time() - t0:7.0f}s] rc={r['returncode']} {r['seconds']:6.1f}s "
                      f"{r['script']} {r['variant']} {r['cfg']}", flush=True)
    print(f"ALL DONE {time.time() - t0:.0f}s, {done} jobs run", flush=True)


if __name__ == "__main__":
    main()
