"""RQ3(b): run pylint (default config) and ruff (default rules and --select ALL) on every
reference script and mutant; record total messages and line-level hits on mutated lines.

Usage: python lint.py   -> results/lint.json
A "hit" = any message whose line is a mutated line. A "new hit" = a hit whose
(line, code) is absent from the reference script at the same line.
"Semantic" hits exclude pure layout codes (line length / whitespace / formatting).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent
OUT = CODE.parent / "results" / "lint.json"
LAYOUT_CODES = {"C0301", "C0303", "C0304", "C0305", "E501", "W291", "W292", "W293", "COM812",
                "E203", "E231", "E225"}
BIN = Path(sys.executable).parent


def run_pylint(path: Path, env) -> list[dict]:
    p = subprocess.run([str(BIN / "pylint"), "--output-format=json", str(path)],
                       capture_output=True, text=True, encoding="utf-8", env=env,
                       cwd=str(CODE))
    msgs = json.loads(p.stdout or "[]")
    return [{"line": m["line"], "code": m["message-id"], "symbol": m["symbol"],
             "msg": m["message"]} for m in msgs]


def run_ruff(path: Path, env, select_all: bool) -> list[dict]:
    cmd = [str(BIN / "ruff"), "check", "--isolated", "--no-cache", "--output-format=json"]
    if select_all:
        cmd += ["--select", "ALL"]
    p = subprocess.run(cmd + [str(path)], capture_output=True, text=True, encoding="utf-8",
                       env=env, cwd=str(CODE))
    msgs = json.loads(p.stdout or "[]")
    return [{"line": m["location"]["row"], "code": m["code"], "msg": m["message"]}
            for m in msgs]


def main():
    env = dict(os.environ)
    env["PYTHONPATH"] = str(CODE)  # so `import common` resolves (not a config change)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYLINTHOME"] = str(CODE.parent / "data" / "cache" / "pylint")
    manifest = json.loads((CODE / "mutants" / "manifest.json").read_text(encoding="utf-8"))
    tools = {"pylint": lambda p: run_pylint(p, env),
             "ruff_default": lambda p: run_ruff(p, env, False),
             "ruff_all": lambda p: run_ruff(p, env, True)}
    ref_msgs = {}
    result = {"reference": {}, "mutants": {}}
    for script in sorted({m["script"] for m in manifest.values()}):
        ref_msgs[script] = {t: f(CODE / "ref" / script) for t, f in tools.items()}
        result["reference"][script] = {t: {"n_messages": len(v), "messages": v}
                                       for t, v in ref_msgs[script].items()}
        print("ref", script, {t: len(v) for t, v in ref_msgs[script].items()}, flush=True)
    for mid, m in manifest.items():
        lines = set(m["lines"])
        entry = {"script": m["script"], "lines": sorted(lines), "tools": {}}
        for t, f in tools.items():
            msgs = f(CODE / "mutants" / f"m_{mid.lower()}.py")
            ref_keys = {(x["line"], x["code"]) for x in ref_msgs[m["script"]][t]}
            hits = [x for x in msgs if x["line"] in lines]
            new_hits = [x for x in hits if (x["line"], x["code"]) not in ref_keys]
            entry["tools"][t] = {
                "n_messages": len(msgs),
                "n_messages_ref": len(ref_msgs[m["script"]][t]),
                "hit": bool(hits), "new_hit": bool(new_hits),
                "semantic_new_hit": any(x["code"] not in LAYOUT_CODES for x in new_hits),
                "hits": hits}
        entry["any_tool_semantic_new_hit"] = any(v["semantic_new_hit"]
                                                 for v in entry["tools"].values())
        result["mutants"][mid] = entry
        print(mid, {t: (v["n_messages"], v["hit"], v["semantic_new_hit"])
                    for t, v in entry["tools"].items()}, flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
