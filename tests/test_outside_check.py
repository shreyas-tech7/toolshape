"""The README's outside check: every outside number comes from results/outside_check.json and every one of ours from a results file."""

from __future__ import annotations

import json
import re
from pathlib import Path

from toolcut.report import outside_check, sections

ROOT = Path(__file__).resolve().parents[1]
REF = json.loads((ROOT / "results" / "outside_check.json").read_text())


def _block() -> str:
    text = (ROOT / "README.md").read_text()
    return text.split("<!-- toolcut:outside:start -->")[1].split("<!-- toolcut:outside:end -->")[0]


def test_readme_has_the_section_in_sync():
    text = (ROOT / "README.md").read_text()
    assert "## Outside check" in text
    assert _block().strip("\n") == sections(ROOT)["outside"]


def test_references_are_outside_links_with_dates():
    assert len(REF["references"]) >= 1
    for r in REF["references"]:
        assert r["url"].startswith("https://") and "toolshape" not in r["url"]
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["published"])
        assert r["before"] > r["after"] > 0
        assert r["ours"] in ("tool_list", "real_input")
        assert r["url"] in _block()


def test_each_reference_number_and_our_number_appear():
    block = _block()
    sizes = json.loads((ROOT / "results" / "tool_sizes.json").read_text())["shapes"]
    assert f"{sizes['A']['bytes']:,}" in block and f"{sizes['C']['bytes']:,}" in block
    for r in REF["references"]:
        assert f"{r['before']:,}" in block and f"{r['after']:,}" in block
    ours = (1 - sizes["C"]["bytes"] / sizes["A"]["bytes"]) * 100
    assert f"{ours:.1f}% smaller" in block


def test_the_gap_and_a_reason_are_stated():
    block = _block()
    assert "The direction matches" in block
    assert "The reason is scale" in block
    assert "reason for the gap" in block


def test_a_stock_mcp_client_lists_every_shape(api):
    """P10: the official MCP SDK client lists each shape's tools with no error, and the README says so."""
    from toolcut.sessions import McpSession

    sizes = json.loads((ROOT / "results" / "tool_sizes.json").read_text())["shapes"]
    for key in "ABCD":
        with McpSession(key, api.url) as client:
            tools = client.list_tools()
        assert len(tools) == sizes[key]["tools"], key
        assert all(t["name"] for t in tools)
    assert "**Stock client.**" in _block()


def test_built_without_a_real_run(tmp_path):
    """A checkout with no recorded run still gets the tool list comparison and no crash."""
    (tmp_path / "results").mkdir()
    for name in ("outside_check.json", "tool_sizes.json"):
        (tmp_path / "results" / name).write_text((ROOT / "results" / name).read_text())
    text = outside_check(tmp_path)
    assert "**Tool list.**" in text and "**Input tokens per task.**" not in text


def test_missing_reference_file_is_reported(tmp_path):
    assert outside_check(tmp_path) == "No outside check yet."
