"""Paired shape comparisons from real episodes: same task, same model, bootstrap over tasks."""

from pathlib import Path

from test_record_results import build

from toolcut.metrics import paired_diff
from toolcut.report import real_paired_table, record_run, sections

ROOT = Path(__file__).resolve().parent.parent


def test_three_pairs_per_model_with_intervals(tmp_path):
    table = real_paired_table(record_run(build(tmp_path, seeds=(1, 2))))
    rows = [ln for ln in table.splitlines() if ln.startswith("| fake:1b")]
    assert [r.split("|")[2].strip() for r in rows] == ["B minus A", "C minus A", "C minus B"]
    assert all("[" in r and "pts" in r for r in rows)
    assert "paired bootstrap over tasks" in table


def test_paired_diff_is_b_minus_a_on_pairs():
    m, lo, hi = paired_diff([0, 0, 1, 1], [1, 1, 1, 1])
    assert m == 0.5 and 0 <= lo <= m <= hi <= 1


def test_readme_shows_the_real_pairs():
    text = (ROOT / "README.md").read_text()
    body = text.split("<!-- toolcut:real_paired:start -->", 1)[1].split("<!-- toolcut:real_paired:end -->", 1)[0].strip()
    assert body == sections(ROOT)["real_paired"]
    assert body.count(" minus ") >= 9
