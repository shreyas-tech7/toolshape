"""S03: the before and after table comes from results/engineering.json, and the README block matches it."""

from __future__ import annotations

import json
from pathlib import Path

from toolcut.report import before_after, sections

ROOT = Path(__file__).resolve().parents[1]


def _data() -> dict:
    return json.loads((ROOT / "results" / "engineering.json").read_text())


def _block() -> str:
    text = (ROOT / "README.md").read_text()
    return text.split("<!-- toolcut:before_after:start -->")[1].split("<!-- toolcut:before_after:end -->")[0]


def test_readme_block_is_the_generated_one():
    assert _block().strip("\n") == before_after(ROOT)
    assert sections(ROOT)["before_after"] == before_after(ROOT)


def test_every_cell_in_the_table_comes_from_the_results_file():
    block = _block()
    data = _data()
    for row in data["measures"]:
        assert row["before"] in block, row
        assert row["after"] in block, row
    for row in data["headline"]:
        assert row["before"] in block, row
        assert row["after"] in block, row


def test_before_side_matches_the_baseline_file():
    """The v0.1 column says the same thing as the baseline file it came from."""
    base = (ROOT / "docs" / "build" / "v2" / "BASELINE.md").read_text()
    measures = {row["measure"]: row for row in _data()["measures"]}
    assert measures["Tests"]["before"].startswith("267")
    assert "267 collected" in base
    assert measures["Line coverage on src/toolcut"]["before"].startswith("88%")
    assert "88%" in base
    assert measures["Type check"]["before"] == "none configured"
    assert "none configured" in base
    assert measures["Mutation score"]["before"] == "none"
    assert "| Mutation score | none |" in base


def test_the_v02_side_is_not_empty():
    for row in _data()["measures"]:
        assert row["after"] and row["after"] != "none", row
    assert _data()["meta"]["before_date"].startswith("2026-")
    assert _data()["meta"]["after_date"].startswith("2026-")
