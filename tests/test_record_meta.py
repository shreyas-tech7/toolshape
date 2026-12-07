"""Run settings (seed, temperature, context length, model digest) are sent, stored and checked."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from toolcut.agent import HttpChat, ollama_digest, run_agent
from toolcut.cli import main
from toolcut.fake_provider import FakeProvider, oracle_traces
from toolcut.runner import RunConfig, RunState, run
from toolcut.sessions import open_session
from toolcut.taskdesk.server import TaskDeskServer
from toolcut.tasks import TASKS_BY_ID


class Stub:
    """A chat client that records each payload and answers with no tool call."""

    def __init__(self):
        self.payloads = []

    def complete(self, payload):
        self.payloads.append(payload)
        return {"choices": [{"message": {"role": "assistant", "content": "Done."}}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}}


@pytest.mark.parametrize("seed", [None, 7])
def test_payload_has_seed_only_when_set(seed):
    with TaskDeskServer() as server, open_session("C", server.url) as session:
        chat = Stub()
        run_agent(TASKS_BY_ID["t01"], session, chat, "m", seed=seed)
    payload = chat.payloads[0]
    assert ("seed" in payload) is (seed is not None)
    if seed is not None:
        assert payload["seed"] == 7


def test_payload_has_max_tokens_only_when_set():
    with TaskDeskServer() as server, open_session("C", server.url) as session:
        chat = Stub()
        run_agent(TASKS_BY_ID["t01"], session, chat, "m")
        run_agent(TASKS_BY_ID["t01"], session, chat, "m", max_tokens=512)
    assert "max_tokens" not in chat.payloads[0] and chat.payloads[1]["max_tokens"] == 512


def test_meta_records_run_settings(tmp_path):
    cfg = RunConfig(tmp_path / "run", model="fake", task_ids=("t01",), shapes=("C",), max_turns=50,
                    seed=3, temperature=0.0, num_ctx=8192, max_tokens=512, model_digest="sha256:abc", lane="ollama")
    with FakeProvider(oracle_traces()) as prov:
        run(cfg, lambda: HttpChat(prov.url, "fake"), log=lambda *_: None)
    meta = json.loads((cfg.run_dir / "state.json").read_text())["meta"]
    assert (meta["seed"], meta["temperature"], meta["num_ctx"], meta["max_tokens"], meta["model_digest"], meta["lane"]) == (3, 0.0, 8192, 512, "sha256:abc", "ollama")


def test_changed_seed_needs_a_new_run_dir(tmp_path):
    cfg = RunConfig(tmp_path / "run", model="fake", task_ids=("t01",), shapes=("C",), seed=1)
    RunState.open(cfg).save()
    with pytest.raises(ValueError, match="seed"):
        RunState.open(RunConfig(tmp_path / "run", model="fake", task_ids=("t01",), shapes=("C",), seed=2))


def test_old_fixtures_still_replay(tmp_path, capsys):
    assert main(["replay", "--out", str(tmp_path / "replay")]) == 0
    assert "0 outcome differences" in capsys.readouterr().out


def test_ollama_digest_reads_tags():
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            body = json.dumps({"models": [{"name": "other:1b", "digest": "zzz"}, {"name": "qwen2.5:3b", "digest": "161ddde4c9cd"},
                                          {"name": "llama3.2:latest", "digest": "34bb5ab01051"}]}).encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(body)

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        base = f"http://127.0.0.1:{srv.server_port}/v1"
        assert ollama_digest(base, "qwen2.5:3b") == "161ddde4c9cd"
        assert ollama_digest(base, "llama3.2") == "34bb5ab01051"  # an untagged pull is listed as :latest
        assert ollama_digest(base, "missing:1b") == ""
    finally:
        srv.shutdown()
    assert ollama_digest("http://127.0.0.1:9/v1", "x", timeout=1) == ""


def test_replay_of_a_seeded_run_matches(tmp_path, capsys):
    cfg = RunConfig(tmp_path / "rec", model="fake", task_ids=("t01", "t12"), shapes=("A", "C"), max_turns=50, seed=5, temperature=0.0)
    with FakeProvider(oracle_traces()) as prov:
        run(cfg, lambda: HttpChat(prov.url, "fake"), log=lambda *_: None)
    assert main(["replay", "--run-dir", str(cfg.run_dir), "--out", str(tmp_path / "out")]) == 0
    assert "0 outcome differences" in capsys.readouterr().out


def test_ollama_digest_ignores_a_body_that_is_not_a_model_list():
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"[1, 2]")

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        assert ollama_digest(f"http://127.0.0.1:{srv.server_port}/v1", "x") == ""
    finally:
        srv.shutdown()
