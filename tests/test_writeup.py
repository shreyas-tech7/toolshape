"""docs/writeup.md: the right length, every number links to where it came from, and each claim matches its own row."""

import gzip
import re
from pathlib import Path

import pytest

from toolcut.report import sections

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs/writeup.md"
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
NUM = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?%?")
SECS = sections(ROOT)

# (text in the write up, generated section, regex its row must match). One entry per figure that names a model,
# a shape or a comparison, so a figure cannot pass just because the same number sits somewhere else on the page.
CLAIMS = [
    ("[14 points more]", "real_paired", r"\| llama3\.2:3b \| D minus A \| 40 \| 14 \[[1-9]\d*, \d+\] pts"),
    ("[21 points more]", "real_paired", r"\| qwen2\.5:3b \| D minus A \| 40 \| 21 \[[1-9]\d*, \d+\] pts"),
    ("[40 points more]", "real_paired", r"\| qwen2\.5:7b \| D minus A \| 40 \| 40 \[[1-9]\d*, \d+\] pts"),
    ("[16 points more]", "real_paired", r"\| llama3\.2:3b \| D minus B \| 40 \| 16 \[[1-9]\d*, \d+\] pts"),
    ("[0 points]", "real_paired", r"\| qwen2\.5:7b \| D minus B \| 40 \| 0 \[-\d+, \d+\] pts"),
    ("matched D at [60%]", "model", r"\| qwen2\.5:7b \| B: [^|]+\| 80 \| 60% .*\n\| qwen2\.5:7b \| C: .*\n\| qwen2\.5:7b \| D: [^|]+\| 80 \| 60% "),
    ("B and A are within noise", "real_paired", r"\| llama3\.2:3b \| B minus A \| 40 \| -?\d+ \[-\d+, \d+\] pts"),
    ("passed [2%](", "model", r"\| qwen2\.5:7b \| C: [^|]+\| 80 \| 2% "),
    ("against [20%](", "model", r"\| qwen2\.5:7b \| A: [^|]+\| 80 \| 20% "),
    ("it passed [0%](", "model", r"\| llama3\.2:3b \| C: [^|]+\| 80 \| 0% "),
    ("[86.3% smaller]", "outside", r"\| tool list bytes [^|]+\| none \| 8,265 \| 1,136 \| 86\.3% less"),
    ("[73.0% fewer]", "outside", r"\| llama3\.2:3b \| [\d,]+ \| [\d,]+ \| 73\.0% less"),
    ("[53.3% more]", "outside", r"\| qwen2\.5:3b \| [\d,]+ \| [\d,]+ \| 53\.3% more"),
    ("[119](", "outside", r"119 of 238 failed shape C episodes ended with an empty reply, a call written as text or giving up"),
    ("[238 failed shape C episodes]", "taxonomy", r"\| failed episodes \| \d+ \| \d+ \| 238 \|"),
    ("[270 of 720]", "taxonomy", r"\| bad arguments \| \d+ \| \d+ \| \d+ \| \d+ \| 270 \|[\s\S]*\| failed episodes( \| \d+){4} \| 720 \|"),
    ("[133](", "taxonomy", r"\| failed episodes \| 193 \| \d+ \| \d+ \| 133 \|"),
    ("passed [26%]", "petstore", r"\| qwen2\.5:7b \| C: [^|]+\| 50 \| 26% "),
    ("against [40%]", "petstore", r"\| qwen2\.5:7b \| A: [^|]+\| 50 \| 40% "),
    ("an interval that includes 0. The two", "petstore", r"\| qwen2\.5:7b \| C minus A \| 25 \| -\d+ \[-\d+, \d+\] pts"),
    ("still passed [0%]", "petstore", r"\| llama3\.2:3b \| C: [^|]+\| 50 \| 0% [\s\S]*\| qwen2\.5:3b \| C: [^|]+\| 50 \| 0% "),
    ("[40 of 40 tasks]", "results", r"(\| [ABCD]: [^|]+\| 40/40 [^|]+\| 0/80 \|[^\n]*\n){4}"),
]


def _prose(text: str) -> str:
    """The text a reader sees: no code spans and no link targets."""
    text = re.sub(r"`[^`]*`", "", text)
    return LINK.sub(lambda m: m.group(1), text)


def test_length():
    words = re.findall(r"[A-Za-z0-9']+", _prose(PAGE.read_text()))
    assert 800 <= len(words) <= 1500, len(words)


def test_numbers_outside_links_are_only_zero():
    """Every figure sits inside a link to its source. The only bare number allowed is 0 (an interval includes 0)."""
    text = LINK.sub("", re.sub(r"`[^`]*`", "", PAGE.read_text()))
    text = re.sub(r"^#.*$", "", text, flags=re.M)
    assert [n for n in NUM.findall(text) if n != "0"] == []


def test_every_linked_number_is_in_the_file_it_links_to():
    """The link target is a file (a results file, or a page `toolcut readme` writes from results/) that holds the figure."""
    links = [(t, u) for t, u in LINK.findall(PAGE.read_text()) if NUM.search(t)]
    assert len(links) >= 20
    missing = []
    for text, target in links:
        path = (PAGE.parent / target.split("#")[0]).resolve()
        assert path.is_file(), target
        raw = path.read_bytes()
        src = (gzip.decompress(raw) if path.suffix == ".gz" else raw).decode()
        for n in NUM.findall(text):
            plain = n.replace(",", "")
            if n not in src and not re.search(rf"[\":\s]{re.escape(plain)}\b", src):
                missing.append((n, target))
    assert missing == []


@pytest.mark.parametrize(("text", "section", "row"), CLAIMS, ids=[c[0] for c in CLAIMS])
def test_claim_matches_its_row(text, section, row):
    assert text in PAGE.read_text(), text
    assert re.search(row, SECS[section]), (section, row)


def test_every_points_figure_has_a_claim():
    quoted = re.findall(r"\[\d+ points[^\]]*\]", PAGE.read_text())
    covered = {c[0] for c in CLAIMS}
    assert quoted and [q for q in quoted if q not in covered] == []


def test_voice_and_sections():
    text = PAGE.read_text()
    for head in ("## The question", "## The setup", "## What the real numbers show", "## What surprised us", "## Limits", "## What to try next"):
        assert head in text, head
    assert text.count(" we ") + text.count("We ") >= 10
