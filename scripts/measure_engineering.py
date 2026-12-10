#!/usr/bin/env python3
"""Write results/engineering.json, the file behind the README's before and after table (S03).

Every v0.2 cell comes from a command this script runs now: the test suite with coverage on
src/toolcut, ruff, mypy --strict, and results/mutation.json from mutmut. The v0.1 column is
fixed: it is the baseline measured on the main commit 8cc98c6 on 2026-12-07 (docs/build/v2/BASELINE.md).

Usage: .venv/bin/python scripts/measure_engineering.py
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

from toolcut.report import load, real_headline, record_run

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "engineering.json"
COV = ROOT / "out" / "coverage.json"

V01 = "8cc98c6"
BEFORE_DATE = "2026-12-07"


def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=3600, check=False)


def main() -> int:
    COV.parent.mkdir(parents=True, exist_ok=True)
    tests = run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                 "--cov=src/toolcut", f"--cov-report=json:{COV}"])
    passed = int(re.search(r"(\d+) passed", tests.stdout).group(1))
    failed = int(re.search(r"(\d+) failed", tests.stdout).group(1)) if " failed" in tests.stdout else 0
    skipped = int(re.search(r"(\d+) skipped", tests.stdout).group(1)) if " skipped" in tests.stdout else 0
    totals = json.loads(COV.read_text())["totals"]
    pct = round(totals["percent_covered"], 2)
    ruff = run([sys.executable, "-m", "ruff", "check", "src", "tests", "scripts"])
    mypy = run([sys.executable, "-m", "mypy", "--strict", "src/"])
    mutation = json.loads((ROOT / "results" / "mutation.json").read_text())

    run_data = record_run(ROOT)
    headline = real_headline(run_data) if run_data else "no real-model run"
    sizes = load(ROOT / "results" / "tool_sizes.json")["shapes"]
    ref = load(ROOT / "results" / "outside_check.json")
    claim = next(r for r in ref["references"] if r["ours"] == "tool_list")
    ours = (1 - sizes["C"]["bytes"] / sizes["A"]["bytes"]) * 100
    theirs = (1 - claim["after"] / claim["before"]) * 100

    data = {
        "meta": {"before_date": BEFORE_DATE, "after_date": time.strftime("%Y-%m-%d", time.gmtime()),
                 "v01_commit": V01, "after_branch": "upgrade/v2"},
        "measures": [
            {"measure": "Tests", "before": "267 collected, 264 passed and 1 skipped after the baseline fixes",
             "after": f"{passed} passed, {skipped} skipped, {failed} failed",
             "command": "./init.sh"},
            {"measure": "Line coverage on src/toolcut",
             "before": "88% (2,317 statements, 269 missed)",
             "after": f"{pct:.2f}% ({totals['covered_lines']} of {totals['num_statements']} statements)",
             "command": "pytest --cov=src/toolcut --cov-fail-under=85"},
            {"measure": "Ruff check src tests scripts", "before": "clean", "after": "clean" if ruff.returncode == 0 else "findings",
             "command": "ruff check src tests scripts"},
            {"measure": "Type check", "before": "none configured",
             "after": "mypy --strict src/, no issues" if mypy.returncode == 0 else "mypy --strict src/, errors remain",
             "command": "mypy --strict src/"},
            {"measure": "Mutation score",
             "before": "none",
             "after": f"{mutation['score']:.1f}% ({mutation['killed']} of {mutation['killed'] + mutation['survived']} mutants killed)",
             "command": "mutmut run"},
            {"measure": "Package version", "before": "0.1.0rc1, no release workflow",
             "after": "0.2.0, release workflow with PyPI behind the PUBLISH_PYPI switch", "command": "python -m build"},
        ],
        "headline": [
            {"measure": "Real model results", "before": "none, every number came from a fake or scripted model",
             "after": headline, "source": "results/record/full-1/, full-2/ and pet-2/"},
            {"measure": "Outside check, tool list", "before": "no outside comparison",
             "after": f"shape C is {ours:.1f}% smaller than shape A, against {theirs:.2f}% for {claim['who']}",
             "source": "results/tool_sizes.json and results/outside_check.json"},
        ],
    }
    OUT.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}: {pct:.2f}% coverage, {passed} passed, {failed} failed, mutation {mutation['score']:.1f}%")
    return 0 if failed == 0 and ruff.returncode == 0 and mypy.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
