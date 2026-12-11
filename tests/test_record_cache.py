"""The replay cache: fixtures pack into one gzipped file, replay reads it, and committed runs replay offline."""

import json
import shutil
from pathlib import Path

import pytest

from toolcut.bundle import pack_fixtures, run_dirs, unpack_fixtures
from toolcut.cli import main

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def scripted_copy(tmp_path):
    dst = tmp_path / "scripted"
    shutil.copytree(ROOT / "runs" / "scripted", dst)
    return dst


def test_pack_round_trip_keeps_every_fixture(scripted_copy, tmp_path):
    before = {p.name: json.loads(p.read_text()) for p in (scripted_copy / "fixtures").glob("*.json")}
    bundle = pack_fixtures(scripted_copy)
    assert bundle.name == "fixtures.json.gz" and not (scripted_copy / "fixtures").exists()
    unpack_fixtures(scripted_copy, tmp_path / "out")
    after = {p.name: json.loads(p.read_text()) for p in (tmp_path / "out" / "fixtures").glob("*.json")}
    assert after == before and len(before) == 160  # 40 tasks x 4 shapes


def test_replay_reads_a_packed_run(scripted_copy, tmp_path, capsys):
    pack_fixtures(scripted_copy)
    assert main(["replay", "--run-dir", str(scripted_copy), "--out", str(tmp_path / "replay")]) == 0
    assert "0 outcome differences" in capsys.readouterr().out


def test_unpack_a_folder_copies_it(scripted_copy, tmp_path):
    unpack_fixtures(scripted_copy, tmp_path / "out")
    assert len(list((tmp_path / "out" / "fixtures").glob("*.json"))) == 160


def test_unpack_without_fixtures_fails(tmp_path):
    (tmp_path / "run").mkdir()
    with pytest.raises(FileNotFoundError):
        unpack_fixtures(tmp_path / "run", tmp_path / "out")


def test_committed_record_runs_replay_offline_and_stay_small(tmp_path):
    base = ROOT / "results" / "record"
    total = sum(p.stat().st_size for p in base.rglob("*") if p.is_file()) if base.exists() else 0
    assert total < 20 * 1024 * 1024
    for i, d in enumerate(run_dirs(ROOT)):
        assert main(["replay", "--run-dir", str(d), "--out", str(tmp_path / f"r{i}")]) == 0, d
