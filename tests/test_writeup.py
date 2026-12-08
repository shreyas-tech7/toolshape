"""docs/writeup.md: the right length, and every number links to the results file it came from."""

import gzip
import re
from pathlib import Path

from toolcut.report import sections

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs/writeup.md"
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
NUM = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?%?")


def _prose(text: str) -> str:
    """The text a reader sees: no code spans and no link targets."""
    text = re.sub(r"`[^`]*`", "", text)
    return LINK.sub(lambda m: m.group(1), text)


def _source(target: str) -> str:
    """Text of the results file a link points at. A folder link counts as the generated sections."""
    path = (PAGE.parent / target).resolve()
    if path.is_file():
        raw = path.read_bytes()
        return (gzip.decompress(raw) if path.suffix == ".gz" else raw).decode()
    return ""


def test_length():
    words = re.findall(r"[A-Za-z0-9']+", _prose(PAGE.read_text()))
    assert 800 <= len(words) <= 1500, len(words)


def test_numbers_outside_links_are_only_zero():
    """Every figure sits inside a link to its source. The only bare number allowed is 0 (an interval includes 0)."""
    text = LINK.sub("", re.sub(r"`[^`]*`", "", PAGE.read_text()))
    text = re.sub(r"^#.*$", "", text, flags=re.M)
    assert [n for n in NUM.findall(text) if n != "0"] == []


def test_every_linked_number_is_in_its_source():
    """A linked figure must appear in the file it links to, or in the tables `toolcut readme` writes from results/."""
    tables = "\n".join(sections(ROOT).values())
    links = [(t, u) for t, u in LINK.findall(PAGE.read_text()) if NUM.search(t)]
    assert len(links) >= 20
    missing = []
    for text, target in links:
        assert target.startswith("../results/"), (text, target)
        src = _source(target) + tables
        for n in NUM.findall(text):
            plain = n.replace(",", "")
            if n not in src and f'"prompt_tokens":{plain}' not in src:
                missing.append((n, target))
    assert missing == []


def test_points_match_the_paired_tables():
    """A difference quoted in points is a row of a paired table, not a number that happens to appear somewhere."""
    tables = sections(ROOT)["real_paired"] + sections(ROOT)["petstore"]
    for n in re.findall(r"\[(\d+) points", PAGE.read_text()):
        assert re.search(rf"\| {n} \[-?\d+, -?\d+\] pts", tables), n


def test_voice_and_sections():
    text = PAGE.read_text()
    for head in ("## The question", "## The setup", "## What the real numbers show", "## What surprised us", "## Limits", "## What to try next"):
        assert head in text, head
    assert text.count(" we ") + text.count("We ") >= 10
