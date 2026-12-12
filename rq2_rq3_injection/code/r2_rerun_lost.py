"""Review R2 (post-hoc) item 4: re-run the runs whose job-log record was lost, into a NEW
output directory, and compare with the original output files.
-> results/r2/rerun/<script>/<variant>__<cfg>.json, results/r2/rerun_lost.json"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
from run_grid import build_chains  # noqa: E402

RES = CODE.parent / "results"
NEW = RES / "r2" / "rerun"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def content_hash(d: dict) -> str:
    """sha256 of the output with config.out (the output path) removed."""
    d = json.loads(json.dumps(d))
    d["config"].pop("out", None)
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()


def main():
    man = list(csv.DictReader(open(RES / "experiment_manifest.csv", encoding="utf-8")))
    lost = [r["run_id"] for r in man if "job-log record lost" in r["execution_status"]]
    jobs = {f"{Path(j['out']).parent.name}/{Path(j['out']).stem}": j
            for c in build_chains("main") for j in c}
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS"):
        env[v] = "1"  # as in the main run (run_main.ps1 -Threads 1)
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    out = []
    for rid in lost:
        j = jobs[rid]
        orig = Path(j["out"])
        new = NEW / orig.parent.name / orig.name
        new.parent.mkdir(parents=True, exist_ok=True)
        cmd = [a if not a.startswith("--out=") else f"--out={new}" for a in j["cmd"]]
        cmd[0] = sys.executable
        t0 = time.time()
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=env, cwd=str(CODE))
        wall = time.time() - t0
        a = json.loads(orig.read_text(encoding="utf-8"))
        b = json.loads(new.read_text(encoding="utf-8")) if new.exists() else None
        diff_keys = [] if b is None else [k for k in ("config", "reported", "checks",
                                                      "diagnostics", "script")
                                          if json.dumps(a.get(k), sort_keys=True)
                                          != json.dumps(b.get(k), sort_keys=True)]
        e = {"run_id": rid, "command": " ".join(cmd[1:]), "returncode": p.returncode,
             "stderr_tail": p.stderr[-800:], "wall_seconds": round(wall, 1),
             "sha256_original": sha(orig), "sha256_rerun": sha(new) if new.exists() else None,
             "byte_identical": new.exists() and sha(orig) == sha(new),
             "differing_sections": diff_keys,
             "config_equal_except_out": b is not None and
             {k: v for k, v in a["config"].items() if k != "out"}
             == {k: v for k, v in b["config"].items() if k != "out"},
             "content_sha256_original": content_hash(a),
             "content_sha256_rerun": content_hash(b) if b else None,
             "content_identical_except_out_path": b is not None and content_hash(a) == content_hash(b),
             "note": "differences only in config.out (output path) are expected"}
        out.append(e)
        print(rid, p.returncode, e["wall_seconds"], e["byte_identical"], diff_keys,
              e["config_equal_except_out"], e["content_identical_except_out_path"],
              e["content_sha256_rerun"][:12], flush=True)
    (RES / "r2" / "rerun_lost.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
