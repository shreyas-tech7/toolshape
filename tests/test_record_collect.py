"""The collect step merges shard folders into results/record/<run_id>/, packs the fixtures and writes status.json."""

import gzip
import json

from toolcut.agent import HttpChat
from toolcut.bundle import run_dirs
from toolcut.cli import main
from toolcut.fake_provider import FakeProvider, oracle_traces
from toolcut.record_collect import collect
from toolcut.runner import RunConfig, run

FIXED = "2026-12-07T12:00:00Z"


def make_shard(shards, name, shape, prov, digest="sha256:aa", result="success"):
    d = shards / f"shard-{name}"
    seed = int(name.split("-s")[-1].split("-")[0])
    cfg = RunConfig(d, model="fake:1b", task_ids=("t01", "t12"), shapes=(shape,), max_turns=50, seed=seed, model_digest=digest, lane="ollama", provider_label="ollama on the runner")
    run(cfg, lambda: HttpChat(prov.url, "fake:1b"), log=lambda *_: None)
    (d / "job.json").write_text(json.dumps({"name": name, "result": result}))
    (d / "tail.log").write_text("\n".join(f"line {i}" for i in range(80)))
    return d


def matrix():
    return {"run_id": "r1", "include": [{"name": f"fake-1b-s1-{s}", "slug": "fake-1b", "seed": 1, "shape": s} for s in "ABC"]}


def test_collect_merges_shards_and_flags_the_missing_one(tmp_path):
    shards = tmp_path / "shards"
    with FakeProvider(oracle_traces()) as prov:
        make_shard(shards, "fake-1b-s1-A", "A", prov)
        make_shard(shards, "fake-1b-s1-C", "C", prov, result="failure")
    out = tmp_path / "results" / "record" / "r1"
    status = collect(shards, out, matrix(), now=FIXED)
    assert status["missing"] == ["fake-1b-s1-B"] and status["finished"] == FIXED
    by = {j["name"]: j for j in status["jobs"]}
    assert by["fake-1b-s1-B"]["result"] == "missing"
    assert by["fake-1b-s1-A"]["done"] == 2 and by["fake-1b-s1-A"].get("tail") is None
    assert len(by["fake-1b-s1-C"]["tail"].splitlines()) == 50  # the last 50 lines of a job that did not succeed
    assert json.loads((out / "status.json").read_text()) == status
    merged = json.loads((out / "fake-1b-s1" / "state.json").read_text())
    assert sorted(k.split("|")[1] for k in merged["items"]) == ["A", "A", "C", "C"] and merged["meta"]["seed"] == 1
    assert not (out / "fake-1b-s1" / "fixtures").exists()
    assert len(json.loads(gzip.decompress((out / "fake-1b-s1" / "fixtures.json.gz").read_bytes()))) == 4


def test_collected_run_replays_offline(tmp_path, capsys):
    shards = tmp_path / "shards"
    with FakeProvider(oracle_traces()) as prov:
        for s in "ABC":
            make_shard(shards, f"fake-1b-s1-{s}", s, prov)
    collect(shards, tmp_path / "results" / "record" / "r1", matrix(), now=FIXED)
    (d,) = run_dirs(tmp_path)
    assert main(["replay", "--run-dir", str(d), "--out", str(tmp_path / "replay")]) == 0
    assert "replayed 6 items, 0 outcome differences" in capsys.readouterr().out


def test_a_changed_model_digest_between_shards_is_reported(tmp_path):
    shards = tmp_path / "shards"
    with FakeProvider(oracle_traces()) as prov:
        make_shard(shards, "fake-1b-s1-A", "A", prov, digest="sha256:aa")
        make_shard(shards, "fake-1b-s1-B", "B", prov, digest="sha256:bb")
    status = collect(shards, tmp_path / "o", matrix(), now=FIXED)
    assert status["warnings"] == ["fake-1b-s1: shards pulled different model digests"]


def test_no_shards_at_all_still_writes_a_status(tmp_path):
    (tmp_path / "shards").mkdir()
    status = collect(tmp_path / "shards", tmp_path / "o", matrix(), now=FIXED)
    assert len(status["missing"]) == 3 and (tmp_path / "o" / "status.json").is_file()
