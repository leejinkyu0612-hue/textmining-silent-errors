"""Exploratory (not pre-registered): BERTopic default language="english" on Korean text.

Builds code/exploratory/bertopic_default_language.py from the reference BERTopic script by
removing the explicit language argument (so BERTopic uses its default "english"), runs it on
NSMC (n=5000, seeds 1-3, multilingual embedding as in the reference), and compares the
keywords with the main-run reference outputs. Writes results/exploratory_bertopic_language.json.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

CODE = Path(__file__).resolve().parent
INJECT = CODE.parent
OLD = 'topic_model = BERTopic(language={"en": "english", "ko": "multilingual"}[lang],\n'
NEW = "topic_model = BERTopic(\n"


def kw_stats(run: dict) -> dict:
    rows = [r for r in run["reported"]["rows"] if r["topic"] >= 0]
    slots = [w for r in rows for w in r["keywords"]]
    return {"n_topics": len(rows),
            "topics_all_keywords_empty": sum(all(w == "" for w in r["keywords"]) for r in rows),
            "keyword_slots": len(slots),
            "empty_keyword_slots": sum(w == "" for w in slots),
            "distinct_nonempty_keywords": len({w for w in slots if w}),
            "outlier_share": run["reported"]["outlier_share"],
            "example_rows": [{"topic": r["topic"], "n_docs": r["n_docs"],
                              "keywords": r["keywords"][:5]} for r in rows[:3]]}


def main():
    src = (CODE / "ref" / "bertopic_topics.py").read_text(encoding="utf-8")
    assert src.count(OLD) == 1
    out_dir = CODE / "exploratory"
    out_dir.mkdir(exist_ok=True)
    script = out_dir / "bertopic_default_language.py"
    script.write_text(src.replace(OLD, NEW), encoding="utf-8")
    env = dict(os.environ, OMP_NUM_THREADS="2", PYTHONIOENCODING="utf-8")
    env.pop("PYTHONPATH", None)
    res = {"note": "exploratory, not in the committed analysis plan", "corpus": "nsmc", "n": 5000,
           "runs": []}
    for seed in (1, 2, 3):
        out = INJECT / "results" / "exploratory" / f"bertopic_default_language__nsmc_seed{seed}.json"
        t0 = time.time()
        p = subprocess.run([sys.executable, str(script), "--corpus=nsmc", "--n=5000",
                            f"--seed={seed}", f"--out={out}"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env=env, cwd=str(CODE))
        entry = {"seed": seed, "returncode": p.returncode, "seconds": round(time.time() - t0, 1)}
        if p.returncode == 0:
            default = json.loads(out.read_text(encoding="utf-8"))
            ref_path = (INJECT / "results" / "main" / "runs" / "bertopic_topics"
                        / f"REF__corpusnsmc_seed{seed}.json")
            entry["default_english"] = kw_stats(default)
            if ref_path.exists():
                ref = json.loads(ref_path.read_text(encoding="utf-8"))
                entry["reference_multilingual"] = kw_stats(ref)
                entry["same_topic_assignment"] = (ref["diagnostics"]["assigned"]
                                                  == default["diagnostics"]["assigned"])
            entry["checks_default"] = default["checks"]
        else:
            entry["stderr_tail"] = p.stderr[-1500:]
        res["runs"].append(entry)
        print(json.dumps({k: v for k, v in entry.items() if k != "example_rows"},
                         ensure_ascii=False)[:600], flush=True)
    (INJECT / "results" / "exploratory_bertopic_language.json").write_text(
        json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
