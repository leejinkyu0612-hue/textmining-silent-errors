"""Review R1 (post-hoc) item 4: linter fairness.

For each mutant, diff the FULL message sets of pylint (default), ruff (default rules) and
ruff --select ALL between the reference script and the mutant script, not only the mutated
line. Messages are matched as a multiset on (code, message text, line after aligning the
mutant to the reference with difflib), so a line shift does not create spurious new messages.
Positive control: a copy of a reference script with an unused import and an undefined name.

Usage: python r1_lint.py  -> results/r1/lint_full_diff.json, lint_full_diff.csv,
                             lint_commands.txt, positive_control/*.py
"""
from __future__ import annotations

import csv
import difflib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

CODE = Path(__file__).resolve().parent
OUT = CODE.parent / "results" / "r1"
PC = OUT / "positive_control"
BIN = Path(sys.executable).parent
LAYOUT = {"C0301", "C0303", "C0304", "C0305", "E501", "W291", "W292", "W293", "COM812",
          "E203", "E231", "E225"}
CMDS = []


def env():
    e = dict(os.environ)
    e["PYTHONPATH"] = str(CODE)
    e["PYTHONIOENCODING"] = "utf-8"
    e["PYLINTHOME"] = str(CODE.parent / "data" / "cache" / "pylint")
    return e


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", env=env(),
                       cwd=str(CODE))
    CMDS.append({"cmd": " ".join(cmd), "exit_code": p.returncode})
    return p


def pylint(path):
    p = run([str(BIN / "pylint"), "--output-format=json", str(path)])
    return p.returncode, [{"line": m["line"], "code": m["message-id"], "symbol": m["symbol"],
                           "msg": m["message"]} for m in json.loads(p.stdout or "[]")]


def ruff(path, select_all):
    cmd = [str(BIN / "ruff"), "check", "--isolated", "--no-cache", "--output-format=json"]
    if select_all:
        cmd += ["--select", "ALL"]
    p = run(cmd + [str(path)])
    return p.returncode, [{"line": m["location"]["row"], "code": m["code"], "symbol": m["code"],
                           "msg": m["message"]} for m in json.loads(p.stdout or "[]")]


TOOLS = {"pylint": pylint, "ruff_default": lambda p: ruff(p, False),
         "ruff_all": lambda p: ruff(p, True)}


def line_map(ref_lines, mut_lines):
    """mutant line number -> reference line number for unchanged lines (else None)."""
    sm = difflib.SequenceMatcher(a=ref_lines, b=mut_lines, autojunk=False)
    mp = {}
    for a, b, n in sm.get_matching_blocks():
        for i in range(n):
            mp[b + i + 1] = a + i + 1
    return mp


def norm(msg):
    """Remove file paths/names from message text (e.g. INP001 names the file itself)."""
    return re.sub(r"`[^`]*\.py`", "`<file>`", msg)


def diff(ref_msgs, mut_msgs, mp):
    def key_ref(m):
        return (m["line"], m["code"], norm(m["msg"]))

    def key_mut(m):
        return (mp.get(m["line"], f"mut:{m['line']}"), m["code"], norm(m["msg"]))

    rc, mc = Counter(map(key_ref, ref_msgs)), Counter(map(key_mut, mut_msgs))
    new = mc - rc
    gone = rc - mc
    new_msgs = []
    for m in mut_msgs:
        k = key_mut(m)
        if new.get(k, 0) > 0:
            new[k] -= 1
            new_msgs.append(m)
    return new_msgs, sum(gone.values())


def classify(m, fault_lines, mid):
    """related = about the injected fault: on a mutated line and not a pure layout code."""
    if m["code"] in LAYOUT:
        return "unrelated (layout/style)"
    if m["line"] in fault_lines:
        return "candidate related (on mutated line)"
    return "unrelated (not on mutated line)"


def main():
    PC.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((CODE / "mutants" / "manifest.json").read_text(encoding="utf-8"))
    versions = {t: subprocess.run([str(BIN / t), "--version"], capture_output=True, text=True,
                                  encoding="utf-8").stdout.strip() for t in ("pylint", "ruff")}
    configs = {}
    for d in [CODE, *CODE.parents]:
        for name in ("pylintrc", ".pylintrc", "pyproject.toml", "setup.cfg", "tox.ini",
                     "ruff.toml", ".ruff.toml"):
            if (d / name).exists():
                configs[str(d / name)] = "present"
    ref_cache = {}
    rows, out = [], {"versions": versions, "config_files_found_on_path": configs or "none",
                     "notes": "pylint: default configuration (no rc file found in the code "
                              "folder or its parents); ruff: --isolated (ignores all config "
                              "files) with default rules, and with --select ALL.",
                     "mutants": {}, "positive_control": {}}
    for script in sorted({m["script"] for m in manifest.values()}):
        ref_cache[script] = {t: f(CODE / "ref" / script) for t, f in TOOLS.items()}
    for mid, m in manifest.items():
        ref_path = CODE / "ref" / m["script"]
        mut_path = CODE / "mutants" / f"m_{mid.lower()}.py"
        mp = line_map(ref_path.read_text(encoding="utf-8").splitlines(),
                      mut_path.read_text(encoding="utf-8").splitlines())
        e = {}
        for t, f in TOOLS.items():
            rc_ref, ref_msgs = ref_cache[m["script"]][t]
            rc_mut, mut_msgs = f(mut_path)
            new, n_gone = diff(ref_msgs, mut_msgs, mp)
            cls = [dict(x, classification=classify(x, set(m["lines"]), mid)) for x in new]
            e[t] = {"exit_ref": rc_ref, "exit_mut": rc_mut, "n_ref": len(ref_msgs),
                    "n_mut": len(mut_msgs), "n_new": len(new), "n_disappeared": n_gone,
                    "new_messages": cls}
            rows.append({"mutant": mid, "tool": t, "n_ref": len(ref_msgs), "n_mut": len(mut_msgs),
                         "n_new": len(new), "n_disappeared": n_gone,
                         "new_codes": "; ".join(f"{x['code']}@{x['line']} ({x['classification']})"
                                                for x in cls),
                         "exit_ref": rc_ref, "exit_mut": rc_mut})
        out["mutants"][mid] = e
    # ---- positive control: unused import + undefined name in a copy of term_count.py
    src = (CODE / "ref" / "term_count.py").read_text(encoding="utf-8").splitlines()
    i_imp = next(i for i, ln in enumerate(src) if ln.startswith("from pathlib import Path"))
    src.insert(i_imp + 1, "import os  # POSITIVE CONTROL: unused import")
    src.append("print(undefined_total)  # POSITIVE CONTROL: undefined name")
    pc_path = PC / "pc_term_count.py"
    pc_path.write_text("\n".join(src) + "\n", encoding="utf-8")
    ref_path = CODE / "ref" / "term_count.py"
    mp = line_map(ref_path.read_text(encoding="utf-8").splitlines(), src)
    pc_lines = {i_imp + 2, len(src)}
    for t, f in TOOLS.items():
        rc_ref, ref_msgs = ref_cache["term_count.py"][t]
        rc_pc, pc_msgs = f(pc_path)
        new, _ = diff(ref_msgs, pc_msgs, mp)
        out["positive_control"][t] = {"exit_ref": rc_ref, "exit_pc": rc_pc,
                                      "injected_lines": sorted(pc_lines),
                                      "new_messages": new,
                                      "detected_unused_import": any(x["line"] == i_imp + 2
                                                                    for x in new),
                                      "detected_undefined_name": any(x["line"] == len(src)
                                                                     for x in new)}
        rows.append({"mutant": "POSITIVE_CONTROL", "tool": t, "n_ref": len(ref_msgs),
                     "n_mut": len(pc_msgs), "n_new": len(new), "n_disappeared": "",
                     "new_codes": "; ".join(f"{x['code']}@{x['line']}" for x in new),
                     "exit_ref": rc_ref, "exit_mut": rc_pc})
    out["commands"] = CMDS
    (OUT / "lint_full_diff.json").write_text(json.dumps(out, indent=1, ensure_ascii=False),
                                             encoding="utf-8")
    with open(OUT / "lint_full_diff.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(OUT / "lint_commands.txt", "w", encoding="utf-8") as fh:
        fh.write(f"# versions: {json.dumps(versions)}\n# env: PYTHONPATH=<code>, PYLINTHOME="
                 f"<inject>/data/cache/pylint, cwd=<code>\n# configs: {configs or 'none'}\n")
        for c in CMDS:
            fh.write(f"exit={c['exit_code']}\t{c['cmd']}\n")
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
