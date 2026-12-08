"""The CLI reproduces the committed numbers that need no model."""

import json

from toolcut import __version__
from toolcut.cli import main


def test_sizes_reproduce_in_process(tmp_path):
    out = tmp_path / "s.json"
    assert main(["sizes", "--transport", "inprocess", "--out", str(out)]) == 0
    got = json.loads(out.read_text())["shapes"]
    want = json.loads(open("results/tool_sizes.json").read())["shapes"]
    assert got == want


def test_export_tools(tmp_path):
    assert main(["export-tools", "--out", str(tmp_path)]) == 0
    a = json.loads((tmp_path / "shape_A.json").read_text())["tools"]
    assert len(a) == 25 and {"name", "description", "inputSchema"} <= set(a[0])


def test_oracle_subset_in_process(tmp_path):
    out = tmp_path / "o.json"
    assert main(["oracle", "--transport", "inprocess", "--shapes", "C", "--out", str(out)]) == 0
    eps = json.loads(out.read_text())["episodes"]
    assert sum(e["passed"] for e in eps if e["agent"] == "oracle") == 40


def test_committed_oracle_results_hold():
    d = json.loads(open("results/oracle.json").read())
    assert d["meta"]["transport"] == "mcp"
    for e in d["episodes"]:
        assert e["passed"] == (e["agent"] == "oracle"), (e["task"], e["shape"], e["agent"])


def test_version(capsys):
    import pytest

    with pytest.raises(SystemExit):
        main(["--version"])
    assert f"toolcut {__version__}" in capsys.readouterr().out


def test_replay_refuses_to_overwrite_its_source(tmp_path):
    import shutil

    src = tmp_path / "run"
    shutil.copytree("runs/scripted", src)
    assert main(["replay", "--run-dir", str(src), "--out", str(src)]) == 2
    assert main(["replay", "--run-dir", str(src), "--out", str(src / "sub")]) == 2
    assert (src / "state.json").exists() and (src / "fixtures").is_dir()


def test_scripted_fresh_refuses_a_folder_that_is_not_a_run(tmp_path):
    (tmp_path / "keep.txt").write_text("x")
    assert main(["scripted", "--fresh", "--run-dir", str(tmp_path)]) == 2
    assert (tmp_path / "keep.txt").exists()


def test_record_needs_key_env():
    import pytest

    with pytest.raises(SystemExit):
        main(["record", "--base-url", "http://127.0.0.1:1", "--model", "m"])



def test_replay_one_task_of_a_record_run(tmp_path):
    """Run as a child process: the MCP client binds sys.stderr when first imported, so no output capture here."""
    import subprocess
    import sys
    from pathlib import Path

    toolcut = str(Path(sys.executable).parent / "toolcut")
    run = "results/record/full-2/qwen2.5-7b-s1"
    cmd = [toolcut, "replay", "--run-dir", run, "--out", str(tmp_path / "r"), "--tasks", "t09", "--show"]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "t09 shape D seed 1: PASS" in proc.stdout and "replayed 1 items, 0 outcome differences" in proc.stdout
    assert main(["replay", "--run-dir", run, "--out", str(tmp_path / "r2"), "--tasks", "t99"]) == 2
    assert main(["replay", "--run-dir", run, "--out", str(tmp_path / "r3"), "--tasks", "t09, t99"]) == 2
