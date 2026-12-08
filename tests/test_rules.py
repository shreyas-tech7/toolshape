"""docs/rules.md: every rule carries numbers, and the generated part matches the results files."""

import re
from pathlib import Path

from toolcut.report import rules_page, sections

ROOT = Path(__file__).resolve().parents[1]


def _block() -> str:
    text = (ROOT / "docs" / "rules.md").read_text()
    return text.split("<!-- toolcut:rules:start -->")[1].split("<!-- toolcut:rules:end -->")[0].strip("\n")


def test_rules_page_matches_results():
    assert _block() == sections(ROOT)["rules"]


def test_each_rule_is_backed_by_a_number():
    rules = re.split(r"^## \d+\. ", _block(), flags=re.M)[1:]
    assert len(rules) >= 4
    for rule in rules:
        body = re.sub(r"`[^`]*`", "", rule.split("\n", 1)[1])  # model names like llama3.2:3b hold digits too
        assert re.search(r"\d[\d,]*( points|%| of \d| tokens| bytes)", body), rule.splitlines()[0]


def test_no_run_means_no_rules(tmp_path):
    assert rules_page(tmp_path) == "No real-model run yet, so no rule has evidence."
