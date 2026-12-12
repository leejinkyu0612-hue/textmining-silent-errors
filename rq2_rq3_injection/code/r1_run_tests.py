"""Review R1 item 3: run the unit tests on the reference scripts, then (exploratory) on each
mutant in place of its reference script. -> results/r1/unit_tests.json, unit_tests_log.txt"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent
OUT = CODE.parent / "results" / "r1"
manifest = json.loads((CODE / "mutants" / "manifest.json").read_text(encoding="utf-8"))
CMD = [sys.executable, "-m", "pytest", "tests", "-q", "-rf", "-p", "no:cacheprovider",
       "-W", "ignore::RuntimeWarning"]


def run(override=""):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    env.pop("K14_SCRIPT_OVERRIDE", None)
    if override:
        env["K14_SCRIPT_OVERRIDE"] = override
    p = subprocess.run(CMD, capture_output=True, text=True, encoding="utf-8", env=env,
                       cwd=str(CODE))
    tail = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else ""
    cnt = {k: int(v) for v, k in re.findall(r"(\d+) (passed|failed|error|errors)", tail)}
    failed = re.findall(r"^FAILED tests/\S+::(\S+)", p.stdout, flags=re.M)
    return {"exit_code": p.returncode, "summary": tail, "counts": cnt, "failed": failed,
            "stdout": p.stdout}


def main():
    res = {"command": " ".join(CMD), "reference": run(), "mutants": {}}
    log = [f"== reference\n{res['reference']['stdout']}"]
    for mid, m in manifest.items():
        r = run(f"{m['script']}=mutants/m_{mid.lower()}.py")
        res["mutants"][mid] = r
        log.append(f"== {mid}\n{r['stdout']}")
        print(mid, r["summary"], r["failed"], flush=True)
    for r in [res["reference"], *res["mutants"].values()]:
        r.pop("stdout")
    print("reference", res["reference"]["summary"])
    (OUT / "unit_tests.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    (OUT / "unit_tests_log.txt").write_text("\n".join(log), encoding="utf-8")


if __name__ == "__main__":
    main()
