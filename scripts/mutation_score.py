"""Write results/mutation.json from the mutmut cache (S05).

The brief asks for a mutmut score on the shape generator and on the sandbox policy. This script
reads `mutmut results --all true`, groups the mutants by module, and writes the score for those two
targets plus the same counts for every other module, so a reader can see the whole picture.

Usage: .venv/bin/python scripts/mutation_score.py
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "mutation.json"
PATTERN = re.compile(r"\s*([\w.]+)__mutmut_\d+: ([a-z][a-z ]*)$")
STATUS = {"killed": "killed", "survived": "survived", "no tests": "no_tests",
          "not checked": "not_checked", "timeout": "timeout", "checking": "not_checked"}


def _counts(items: dict[str, dict[str, int]]) -> dict[str, int]:
    out = {"total": 0, "killed": 0, "survived": 0, "no_tests": 0, "not_checked": 0}
    for row in items.values():
        for key, value in row.items():
            out[key] = out.get(key, 0) + value
        out["total"] += sum(row.values())
    return out


def _score(counts: dict[str, int]) -> float:
    tested = counts["killed"] + counts["survived"]
    return round(100 * counts["killed"] / tested, 1) if tested else 0.0


def main() -> int:
    proc = subprocess.run([sys.executable, "-m", "mutmut", "results", "--all", "true"],
                          cwd=ROOT, capture_output=True, text=True, timeout=600, check=False)
    per: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for line in proc.stdout.splitlines():
        m = PATTERN.match(line)
        if not m:
            continue
        module, status = m.group(1).rsplit(".", 1)[0], STATUS[m.group(2).strip()]
        per[module][status] += 1
    if not per:
        print("no mutmut results in the cache: run `mutmut run` first", file=sys.stderr)
        return 1
    targets = {
        "shapes": _counts({k: v for k, v in per.items() if k.startswith("toolcut.shapes")}),
        "sandbox": _counts({k: v for k, v in per.items() if k == "toolcut.sandbox"}),
    }
    total = _counts(per)
    data = {
        "meta": {"date": time.strftime("%Y-%m-%d", time.gmtime()), "tool": "mutmut 3.10.0",
                 "tests": "tests/test_shapes.py, tests/test_shape_d.py, tests/test_sandbox.py",
                 "how": "python scripts/mutation_score.py reads `mutmut results --all true`"},
        "score": _score(_counts(targets)),
        "killed": sum(t["killed"] for t in targets.values()),
        "survived": sum(t["survived"] for t in targets.values()),
        "total": sum(t["total"] for t in targets.values()),
        "targets": targets,
        "all_files": total,
        "modules": {k: dict(v) for k, v in sorted(per.items())},
    }
    OUT.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}: targets {data['score']:.1f}% "
          f"({data['killed']} killed, {data['survived']} survived of {data['total']}), "
          f"whole package {_score(total):.1f}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
