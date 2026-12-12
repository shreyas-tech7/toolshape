"""record/request.json becomes the job matrix of the record workflow. Bad input is refused before any job starts."""

import json
from pathlib import Path

import pytest

from toolcut.cli import main as cli_main
from toolcut.record_request import build_matrix, main, pick_tasks, validate
from toolcut.tasks import TASKS

ROOT = Path(__file__).resolve().parent.parent


def req(**kw):
    base = {"run_id": "r1", "models": [{"tag": "qwen2.5:3b", "family": "qwen"}, {"tag": "llama3.2:3b", "family": "llama"}],
            "seeds": [1, 2], "tasks": "all", "shapes": ["A", "B", "C"], "max_turns": 30, "max_tokens": 1024, "num_ctx": 32768, "temperature": 0}
    base.update(kw)
    return base


def test_matrix_has_one_job_per_model_seed_shape():
    m = build_matrix(req())
    assert len(m["include"]) == 2 * 2 * 3
    job = m["include"][0]
    assert {"model", "family", "seed", "shape", "tasks", "slug", "name"} <= set(job)
    assert job["slug"] == "qwen2.5-3b" and job["name"] == "qwen2.5-3b-s1-A"
    assert len({j["name"] for j in m["include"]}) == len(m["include"])
    assert (m["run_id"], m["max_turns"], m["max_tokens"], m["num_ctx"], m["temperature"]) == ("r1", 30, 1024, 32768, 0)


def test_all_tasks_and_an_explicit_list():
    assert pick_tasks("all") == [t.id for t in TASKS]
    assert pick_tasks(["t03", "t01"]) == ["t03", "t01"]


def test_stratified_sample_covers_every_category():
    ids = pick_tasks(6)
    by_id = {t.id: t.category for t in TASKS}
    assert len(ids) == len(set(ids)) == 6
    assert {by_id[i] for i in ids} == {t.category for t in TASKS}
    assert pick_tasks(24) and len(pick_tasks(24)) == 24


@pytest.mark.parametrize("bad", [
    dict(run_id="a;rm -rf"), dict(run_id=".."), dict(run_id="."), dict(run_id="-x"),
    dict(seeds=[1, 1]), dict(shapes=["A", "A"]), dict(models=[{"tag": "qwen2.5:3b", "family": "q"}, {"tag": "qwen2.5-3b", "family": "q"}]),
    dict(seeds=list(range(300))), dict(run_id=""), dict(run_id="x" * 41), dict(models=[]), dict(seeds=[]),
    dict(shapes=["A", "Z"]), dict(tasks=["t99"]), dict(tasks=0), dict(tasks=41), dict(max_turns=0), dict(max_tokens=0),
    dict(models=[{"tag": "q;id", "family": "q"}]), dict(models=[{"tag": "ok:1b"}]), dict(temperature=-1),
])
def test_bad_requests_are_refused(bad):
    with pytest.raises(ValueError):
        validate(req(**bad))


def test_main_prints_json_and_exits_2_on_bad_input(tmp_path, capsys):
    good = tmp_path / "good.json"
    good.write_text(json.dumps(req()))
    assert main(["--request", str(good)]) == 0
    assert len(json.loads(capsys.readouterr().out)["include"]) == 12
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(req(shapes=["Z"])))
    assert main(["--request", str(bad)]) == 2


def test_the_committed_request_is_valid():
    validate(json.loads((ROOT / "record" / "request.json").read_text()))


def test_record_accepts_the_new_flags(capsys):
    with pytest.raises(SystemExit) as e:
        cli_main(["record", "--help"])
    assert e.value.code == 0
    out = capsys.readouterr().out
    for flag in ("--seed", "--temperature", "--num-ctx", "--lane", "--key-env"):
        assert flag in out


def test_record_needs_a_key_env_except_for_the_ollama_lane(tmp_path):
    from toolcut.fake_provider import FakeProvider, oracle_traces

    with pytest.raises(SystemExit) as e:
        cli_main(["record", "--base-url", "http://127.0.0.1:1", "--model", "m", "--run-dir", str(tmp_path / "a")])
    assert e.value.code == 2
    # With the ollama lane and a local server, the run goes ahead with no key.
    with FakeProvider(oracle_traces()) as prov:
        rc = cli_main(["record", "--base-url", prov.url, "--model", "fake", "--lane", "ollama", "--seed", "4", "--tasks", "t01",
                       "--shapes", "C", "--transport", "inprocess", "--run-dir", str(tmp_path / "b")])
    assert rc == 0
    meta = json.loads((tmp_path / "b" / "state.json").read_text())["meta"]
    assert (meta["seed"], meta["lane"], meta["provider"]) == (4, "ollama", "ollama on the runner")


def test_a_run_id_that_already_has_results_is_refused(tmp_path, capsys):
    """After a merge to main the same request.json started full-1 again and the bot pushed new results to main."""
    good = tmp_path / "req.json"
    good.write_text(json.dumps(req(run_id="done-1")))
    results = tmp_path / "results" / "record"
    assert main(["--request", str(good), "--results", str(results)]) == 0
    (results / "done-1").mkdir(parents=True)
    capsys.readouterr()
    assert main(["--request", str(good), "--results", str(results)]) == 2
    assert "already" in capsys.readouterr().err


def test_record_workflow_never_runs_on_main():
    text = (ROOT / ".github" / "workflows" / "record.yml").read_text()
    assert "branches-ignore:" in text and '- "main"' in text
    assert "--results results/record" in text
