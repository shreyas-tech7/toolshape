"""Standard files from the December 2026 cleanup, and the eval cases they point to."""

import json
from pathlib import Path

import pytest

from toolcut.sandbox import ScriptRejected, check_script

ROOT = Path(__file__).resolve().parent.parent
STANDARD = ["AGENTS.md", "CLAUDE.md", "README.md", "docs/RUNBOOK.md", "docs/SCOPE.md", ".env.example", ".gitignore",
            ".gitattributes", "evals/cases.jsonl"]
CASES = [json.loads(ln) for ln in (ROOT / "evals/cases.jsonl").read_text().splitlines() if ln.strip()]


def test_standard_files_exist():
    assert [f for f in STANDARD if not (ROOT / f).is_file()] == []


def test_claude_md_imports_agents_md():
    assert "@AGENTS.md" in (ROOT / "CLAUDE.md").read_text().splitlines()


def test_eval_cases_are_well_formed():
    assert 5 <= len(CASES) <= 10
    assert len({c["id"] for c in CASES}) == len(CASES)


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_sandbox_eval_case(case):
    code, want = case["input"]["code"], case["expected"]
    if want["verdict"] == "allowed":
        check_script(code)
    else:
        with pytest.raises(ScriptRejected, match=want["reason_contains"]):
            check_script(code)
