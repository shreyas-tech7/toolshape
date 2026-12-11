"""The docs site config: every nav page exists, every docs page is either in the nav or left out on purpose,
and the generated CLI reference is current."""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = (ROOT / "site/mkdocs.yml").read_text()


def _nav() -> set[str]:
    nav = CONFIG.split("\nnav:\n", 1)[1].split("\n# ", 1)[0].split("\nvalidation:", 1)[0]
    return set(re.findall(r":\s+(\S+\.md)\s*$", nav, flags=re.M))


def _excluded() -> set[str]:
    block = CONFIG.split("exclude_docs: |\n", 1)[1]
    return {ln.strip() for ln in block.splitlines() if ln.startswith("  ") and ln.strip()}


def test_nav_pages_exist():
    nav = _nav()
    assert {"index.md", "quickstart.md", "results.md", "DESIGN.md", "cli.md", "RUNBOOK.md", "writeup.md"} <= nav
    assert [p for p in nav if not (ROOT / "docs" / p).is_file()] == []


def test_every_docs_page_is_in_the_nav_or_excluded():
    pages = {p.name for p in (ROOT / "docs").glob("*.md")}
    assert sorted(pages - _nav() - _excluded()) == []


def test_requirements_are_pinned():
    lines = [ln for ln in (ROOT / "site/requirements.txt").read_text().splitlines() if ln.strip()]
    assert lines and all(re.fullmatch(r"[a-z0-9-]+==[\d.]+", ln) for ln in lines)


def test_design_doc_has_the_parts():
    text = (ROOT / "docs/DESIGN.md").read_text()
    for head in ("## Context", "## Goals", "## Non goals", "## Design", "## Alternatives weighed", "## Trade offs", "## Risks"):
        assert head in text, head


def test_runbook_covers_the_record_lane():
    text = (ROOT / "docs/RUNBOOK.md").read_text()
    assert "## Rerun the record lane" in text and "## Recover from a failed record run" in text


def test_cli_reference_is_current():
    proc = subprocess.run([sys.executable, str(ROOT / "scripts/make_cli_reference.py"), "--check"], capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stdout + proc.stderr
