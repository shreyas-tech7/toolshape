"""The real-model tables are computed from results/record/ and nothing else."""

import json
import shutil
from pathlib import Path

from test_record_collect import FIXED, make_shard

from toolcut.fake_provider import FakeProvider, oracle_traces
from toolcut.record_collect import collect
from toolcut.report import model_table, record_run, status_line

ROOT = Path(__file__).resolve().parent.parent


def build(tmp_path, run_id="r1", finished=FIXED, shapes="ABC", seeds=(1,)):
    matrix = {"run_id": run_id, "include": [{"name": f"fake-1b-s{s}-{sh}", "slug": "fake-1b", "seed": s, "shape": sh} for s in seeds for sh in "ABC"]}
    shards = tmp_path / f"shards-{run_id}"
    with FakeProvider(oracle_traces()) as prov:
        for s in seeds:
            for sh in shapes:
                make_shard(shards, f"fake-1b-s{s}-{sh}", sh, prov)
    collect(shards, tmp_path / "results" / "record" / run_id, matrix, now=finished)
    return tmp_path


def test_no_record_dir_means_no_run(tmp_path):
    assert record_run(tmp_path) is None


def test_table_has_a_row_per_model_and_shape_with_intervals(tmp_path):
    build(tmp_path, seeds=(1, 2))
    table = model_table(record_run(tmp_path))
    rows = [ln for ln in table.splitlines() if ln.startswith("| fake:1b")]
    assert len(rows) == 3
    assert rows[0].split("|")[2].strip() == "A: one tool per endpoint"
    assert "| 4 |" in rows[0] and "100% [34%, 100%]" in rows[0]  # 2 tasks x 2 seeds, all pass. The unit is the task, so n is 2, not 4
    assert "results/record/r1" in table and "seeds 1 and 2" in table and "ollama on the runner" in table
    assert "digest aa" in table and "usage field" in table
    assert "not frontier models" in table


def test_the_newest_run_is_the_one_shown(tmp_path):
    build(tmp_path, "r1", "2026-12-06T00:00:00Z")
    build(tmp_path, "r2", "2026-12-07T00:00:00Z")
    assert record_run(tmp_path)["run_id"] == "r2"


def test_a_shard_that_did_not_finish_is_stated(tmp_path):
    build(tmp_path, shapes="AC")
    table = model_table(record_run(tmp_path))
    assert "1 of 3 jobs did not finish" in table and "status.json" in table


def test_status_line_leads_with_real_numbers_when_a_run_exists(tmp_path):
    build(tmp_path)
    sizes = json.loads((ROOT / "results" / "tool_sizes.json").read_text())
    oracle = json.loads((ROOT / "results" / "oracle.json").read_text())
    line = status_line(sizes, oracle, record_run(tmp_path))
    assert "fake:1b" in line and "A 100% [34%, 100%]" in line
    assert "No real model has run yet" not in line
    assert "No real model has run yet" in status_line(sizes, oracle, None)


def test_readme_check_catches_a_hand_edited_real_number(tmp_path, monkeypatch):
    from toolcut.cli import main

    repo = build(tmp_path)
    (repo / "docs").mkdir(exist_ok=True)
    for name in ("README.md", "docs/rules.md", "docs/results.md"):
        shutil.copy(ROOT / name, repo / name)
    for name in ("tool_sizes.json", "oracle.json"):
        shutil.copy(ROOT / "results" / name, repo / "results" / name)
    (repo / "runs" / "scripted").mkdir(parents=True)
    shutil.copy(ROOT / "runs" / "scripted" / "state.json", repo / "runs" / "scripted" / "state.json")
    monkeypatch.chdir(repo)
    monkeypatch.setattr("toolcut.cli.ROOT", repo)
    assert main(["readme"]) == 0 and main(["readme", "--check"]) == 0
    text = (repo / "README.md").read_text()
    head, rest = text.split("<!-- toolcut:model:start -->", 1)
    block, tail = rest.split("<!-- toolcut:model:end -->", 1)
    assert "100% [34%, 100%]" in block
    (repo / "README.md").write_text(head + "<!-- toolcut:model:start -->" + block.replace("100%", "99%", 1) + "<!-- toolcut:model:end -->" + tail)
    assert main(["readme", "--check"]) == 1
