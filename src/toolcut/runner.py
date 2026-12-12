"""A resumable record or replay run over (task, shape, rep).

State lives in runs/<run_id>/state.json. Each item is pending, done or failed. The file is
rewritten atomically after every item, so a killed run loses at most the item in flight.
Running the same command again skips done items and retries failed ones up to max_attempts.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import apis
from .agent import Fixture, RecordingChat, ReplayChat, run_agent
from .harness import run_episode
from .sessions import open_session
from .tasks import TASKS

PENDING, DONE, FAILED = "pending", "done", "failed"


def item_key(task_id: str, shape: str, rep: int) -> str:
    return f"{task_id}|{shape}|{rep}"


@dataclass
class RunConfig:
    run_dir: Path
    model: str
    mode: str = "record"  # record or replay
    shapes: tuple[str, ...] = ("A", "B", "C")
    task_ids: tuple[str, ...] = tuple(t.id for t in TASKS)
    reps: int = 1
    transport: str = "inprocess"
    max_turns: int = 20
    max_attempts: int = 3
    provider_label: str = ""
    seed: int | None = None
    temperature: float = 0.0
    num_ctx: int | None = None
    max_tokens: int | None = None
    model_digest: str = ""
    lane: str = ""
    api: str = "taskdesk"


class RunState:
    def __init__(self, path: Path, meta: dict[str, Any], items: dict[str, dict[str, Any]]):
        self.path = path
        self.meta = meta
        self.items = items
        self.scope: set[str] | None = None

    @classmethod
    def open(cls, cfg: RunConfig) -> RunState:
        path = cfg.run_dir / "state.json"
        keys = [item_key(t, s, r) for t in cfg.task_ids for s in cfg.shapes for r in range(cfg.reps)]
        if path.exists():
            d = json.loads(path.read_text())
            for field_name, old in (("model", None), ("transport", None), ("max_turns", None), ("seed", None), ("temperature", 0.0), ("api", "taskdesk")):
                if d["meta"].get(field_name, old) != getattr(cfg, field_name):
                    raise ValueError(f"{path} was recorded with {field_name}={d['meta'].get(field_name, old)!r}. "
                                     "Use a new --run-dir for a different setting.")
            items = d["items"]
            for k in keys:
                items.setdefault(k, {"status": PENDING, "attempts": 0})
            st = cls(path, d["meta"], items)
            st.scope = set(keys)
            return st
        meta = {"model": cfg.model, "mode": cfg.mode, "provider": cfg.provider_label, "transport": cfg.transport,
                "max_turns": cfg.max_turns, "created": time.strftime("%Y-%m-%d", time.gmtime())}
        if cfg.api != "taskdesk":  # TaskDesk runs from before the second API carry no api field
            meta["api"] = cfg.api
        if cfg.mode == "record":
            meta.update(seed=cfg.seed, temperature=cfg.temperature, num_ctx=cfg.num_ctx, max_tokens=cfg.max_tokens, model_digest=cfg.model_digest, lane=cfg.lane)
        st = cls(path, meta, {k: {"status": PENDING, "attempts": 0} for k in keys})
        st.scope = set(keys)
        return st

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"meta": self.meta, "items": self.items}, indent=1, sort_keys=True))
        tmp.replace(self.path)

    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {PENDING: 0, DONE: 0, FAILED: 0}
        for it in self.items.values():
            out[it["status"]] += 1
        return out

    def todo(self, max_attempts: int) -> list[str]:
        return [k for k, it in self.items.items() if (self.scope is None or k in self.scope)
                and (it["status"] == PENDING or (it["status"] == FAILED and it["attempts"] < max_attempts))]


def fixture_path(run_dir: Path, key: str) -> Path:
    return run_dir / "fixtures" / (key.replace("|", "-") + ".json")


def run(cfg: RunConfig, chat_factory: Callable[[], Any] | None = None, limit: int | None = None,
        log: Callable[..., None] = print) -> RunState:
    """chat_factory() returns the live chat client for record mode. Replay mode reads fixtures."""
    if cfg.mode != "replay" and chat_factory is None:
        raise ValueError("record mode needs a chat factory")
    factory = chat_factory
    state = RunState.open(cfg)
    state.save()
    todo = state.todo(cfg.max_attempts)
    if limit is not None:
        todo = todo[:limit]
    by_id = apis.tasks(cfg.api)
    system = apis.system_prompt(cfg.api)
    with apis.server(cfg.api) as server:
        sessions: dict[str, Any] = {}
        try:
            for key in todo:
                task_id, shape, _rep = key.split("|")
                item = state.items[key]
                item["attempts"] += 1
                fpath = fixture_path(cfg.run_dir, key)
                chat: Any
                fixture: Fixture | None
                if cfg.mode == "replay":
                    if not fpath.exists():
                        item.update(status=FAILED, error="no fixture recorded for this item")
                        state.save()
                        continue
                    chat = ReplayChat(Fixture.load(fpath))
                    fixture = None
                else:
                    fixture = Fixture({"key": key, "model": cfg.model, "provider": cfg.provider_label})
                    assert factory is not None
                    chat = RecordingChat(factory(), fixture)
                if shape not in sessions:
                    sessions[shape] = open_session(shape, server.url, cfg.transport, cfg.api)

                def agent(task: Any, session: Any, chat: Any = chat) -> Any:
                    stats = run_agent(task, session, chat, cfg.model, max_turns=cfg.max_turns, temperature=cfg.temperature, seed=cfg.seed,
                                      max_tokens=cfg.max_tokens, system=system)
                    if isinstance(chat, ReplayChat):
                        chat.check_used()
                    return stats

                named: Any = agent
                named.name = "model"
                ep = run_episode(server, sessions[shape], by_id[task_id], shape, named, cfg.api)
                if ep.error:
                    item.update(status=FAILED, error=ep.error)
                    log(f"{key}: failed: {ep.error}")
                else:
                    item.update(status=DONE, episode=ep.as_dict(), error=None)
                    if fixture is not None:
                        fixture.save(fpath)
                    log(f"{key}: {'pass' if ep.passed else 'fail'} in {ep.tool_calls} calls")
                state.save()
        finally:
            for s in sessions.values():
                s.close()
    return state
