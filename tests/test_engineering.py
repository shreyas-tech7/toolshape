"""S05 files check themselves: the coverage floor, the type check, the supply-chain workflows,
the pinned actions and the mutation score in the README.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"


def test_ci_runs_the_coverage_floor_and_the_type_check():
    ci = (WORKFLOWS / "ci.yml").read_text()
    assert "--cov-fail-under=85" in ci
    assert "mypy --strict src/" in ci


def test_pyproject_configures_every_tool():
    text = (ROOT / "pyproject.toml").read_text()
    for need in ("pytest-cov", "hypothesis", "mypy", "mutmut", "strict = true", "fail_under = 85",
                 "only_mutate", "src/toolcut/shapes/*", "src/toolcut/sandbox.py"):
        assert need in text, need


def test_every_action_is_pinned_by_sha():
    used = []
    for path in sorted(WORKFLOWS.glob("*.yml")):
        used += re.findall(r"uses:\s*([^\s#]+)", path.read_text())
    assert used
    bad = [a for a in used if a.startswith("docker://") is False and not re.fullmatch(r"[^@]+@[0-9a-f]{40}", a)]
    assert bad == []


def test_supply_chain_workflows_exist():
    for name in ("codeql.yml", "scorecard.yml"):
        text = (WORKFLOWS / name).read_text()
        assert "permissions" in text and "uses:" in text
    assert "contents: read" in (WORKFLOWS / "codeql.yml").read_text()
    assert "security-events: write" in (WORKFLOWS / "scorecard.yml").read_text()


def test_dependabot_covers_pip_and_actions():
    text = (ROOT / ".github" / "dependabot.yml").read_text()
    assert "package-ecosystem: pip" in text
    assert "package-ecosystem: github-actions" in text
    assert "interval: weekly" in text


def test_the_mutation_score_is_recorded_and_shown_in_the_readme():
    data = json.loads((ROOT / "results" / "mutation.json").read_text())
    assert data["total"] > 0
    assert data["killed"] + data["survived"] <= data["total"]
    assert 0.0 <= data["score"] <= 100.0
    assert data["score"] == round(100 * data["killed"] / (data["killed"] + data["survived"]), 1)
    readme = (ROOT / "README.md").read_text()
    assert f"{data['score']:.1f}%" in readme
    assert "mutmut" in readme


def test_coverage_and_mutation_targets_are_named():
    data = json.loads((ROOT / "results" / "mutation.json").read_text())
    assert {"shapes", "sandbox"} <= set(data["targets"])
    for target, counts in data["targets"].items():
        assert counts["total"] > 0, target
