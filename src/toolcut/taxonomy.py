"""Failure taxonomy for real-model episodes.

Each failed episode is replayed offline from its committed fixtures, so the full transcript (model
turns and tool results) comes back without a model. Plain rules then tag it. One primary tag per
episode, picked in a fixed order, plus every tag that applies.

    python -m toolcut.taxonomy --out results/taxonomy.json
"""

from __future__ import annotations

import argparse
import gzip
import json
import re
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .agent import Fixture, ReplayChat, run_agent
from .bundle import BUNDLE, run_dirs
from .harness import run_episode
from .sessions import open_session
from .taskdesk.server import TaskDeskServer
from .tasks import TASKS_BY_ID

# Primary tag order: the first tag that applies wins.
ORDER = ("loop", "wrong tool", "invented field", "bad code", "bad arguments", "call as text", "empty reply", "gave up", "wrong end state")
DEFINITIONS = {
    "call as text": "the last reply writes a tool call as JSON text instead of making the call, so nothing runs",
    "empty reply": "the last reply has no text and no tool call, though the model produced tokens (most often a tool call the server could not parse)",
    "loop": "the same call with the same arguments three or more times, or the turn limit was hit",
    "wrong tool": "a call to a tool name that is not in the list",
    "invented field": "an argument, keyword or result key that does not exist",
    "bad code": "a run_code script that failed: syntax, a blocked name, a crash in the script",
    "bad arguments": "a call refused for its argument values: wrong type, missing, not found, not allowed",
    "gave up": "the model stopped after errors without a successful write, or made no call at all",
    "wrong end state": "every call worked but the final data does not match the task",
}

_INVENTED = re.compile(r"unexpected keyword|unexpected argument|got an unexpected|additional ?properties|unknown (argument|field|parameter|query|body)|"
                       r"has no attribute|KeyError|is not a valid parameter|not allowed: |unknown params", re.I)
_CODE = re.compile(r"SyntaxError|NameError|IndentationError|blocked|not allowed to import|Traceback|AttributeError|TypeError: .*object|"
                   r"timed out|ZeroDivisionError|IndexError|UnboundLocalError", re.I)
_AS_TEXT = re.compile(r'"name"\s*:\s*"[^"]+"\s*,\s*"(parameters|arguments)')
WRITE_PREFIXES = ("create_", "update_", "delete_", "add_", "remove_", "assign_", "archive_", "deactivate_", "move_", "set_",
                  "close_", "reopen_", "bulk_", "label_", "unlabel_", "comment", "rename_", "run_code")


def _calls(messages: list[dict[str, Any]]) -> list[tuple[str, str, str, bool]]:
    """(tool name, argument text, result text, is_error) for every tool call in the transcript."""
    results = {m.get("tool_call_id"): m.get("content", "") for m in messages if m.get("role") == "tool"}
    out = []
    for m in messages:
        for c in m.get("tool_calls") or []:
            fn = c.get("function") or {}
            text = results.get(c.get("id"), "")
            out.append((str(fn.get("name", "")), str(fn.get("arguments") or ""), text, text.startswith("ERROR")))
    return out


def tag(messages: list[dict[str, Any]], episode: dict[str, Any], tool_names: set[str]) -> list[str]:
    """Every tag that applies to one failed episode, in ORDER."""
    extra = episode.get("extra") or {}
    calls = _calls(messages)
    tags = set()
    last = next((m for m in reversed(messages) if m.get("role") == "assistant"), {})
    text = (last.get("content") or "").strip()
    if not last.get("tool_calls") and not text and extra.get("completion_tokens", 0) > 0:
        tags.add("empty reply")
    if not last.get("tool_calls") and _AS_TEXT.search(text):
        tags.add("call as text")
    seen = Counter((n, a) for n, a, _, _ in calls)
    if extra.get("stop") == "max_turns" or any(v >= 3 for v in seen.values()):
        tags.add("loop")
    for name, _args, text, err in calls:
        if name not in tool_names:
            tags.add("wrong tool")
            continue
        if not err:
            continue
        if _INVENTED.search(text):
            tags.add("invented field")
        elif name == "run_code" and _CODE.search(text):
            tags.add("bad code")
        else:
            tags.add("bad arguments")
    ok_write = any(not err and name.startswith(WRITE_PREFIXES) for name, _, _, err in calls)
    if not tags & {"empty reply", "call as text"} and (not calls or (not ok_write and any(err for *_, err in calls))):
        tags.add("gave up")
    if not tags:
        tags.add("wrong end state")
    return [t for t in ORDER if t in tags]


class _Capture:
    """Wraps the replay chat and keeps the last request and reply, which hold the whole transcript."""

    def __init__(self, inner: Any):
        self.inner = inner
        self.payload: dict[str, Any] = {}
        self.reply: dict[str, Any] = {}

    def complete(self, payload: dict[str, Any]) -> dict[str, Any]:
        resp: dict[str, Any] = self.inner.complete(payload)
        self.payload, self.reply = payload, resp
        return resp


def transcript(cap: _Capture) -> list[dict[str, Any]]:
    """The agent loop appends to the same list it sends, so the last request holds every turn and tool result."""
    return [dict(m) for m in cap.payload.get("messages", [])]


def failed_transcripts(run_dir: Path) -> dict[str, tuple[dict[str, Any], list[dict[str, Any]]]]:
    """key -> (episode, transcript) for every failed item of one committed run, replayed in process."""
    return replay_transcripts(run_dir, lambda key, ep: not ep["passed"])


def replay_transcripts(run_dir: Path, select: Callable[[str, dict[str, Any]], bool]) -> dict[str, tuple[dict[str, Any], list[dict[str, Any]]]]:
    """key -> (episode, transcript) for every done item of one committed run that select(key, episode) keeps."""
    state = json.loads((run_dir / "state.json").read_text())
    meta = state["meta"]
    bundle = json.loads(gzip.decompress((run_dir / BUNDLE).read_bytes()))
    chosen = {k: it["episode"] for k, it in state["items"].items() if it.get("status") == "done" and select(k, it["episode"])}
    out: dict[str, tuple[dict[str, Any], list[dict[str, Any]]]] = {}
    with TaskDeskServer() as server:
        sessions: dict[str, Any] = {}
        try:
            for key in sorted(chosen):
                task_id, shape, _ = key.split("|")
                if shape not in sessions:
                    sessions[shape] = open_session(shape, server.url, "inprocess")
                fx = bundle[key.replace("|", "-") + ".json"]
                cap = _Capture(ReplayChat(Fixture(fx["meta"], fx["exchanges"])))

                def agent(task: Any, session: Any, cap: Any = cap) -> Any:
                    return run_agent(task, session, cap, meta["model"], max_turns=meta["max_turns"], temperature=meta.get("temperature", 0.0),
                                     seed=meta.get("seed"), max_tokens=meta.get("max_tokens"))

                named: Any = agent
                named.name = "model"
                ep = run_episode(server, sessions[shape], TASKS_BY_ID[task_id], shape, named)
                if ep.passed != chosen[key]["passed"] or ep.error:
                    raise RuntimeError(f"{run_dir.name} {key}: replay does not match the record ({ep.error})")
                out[key] = (chosen[key], transcript(cap))
        finally:
            for s in sessions.values():
                s.close()
    return out


def build(root: Path, run_id: str | None = None) -> dict[str, Any]:
    """Tag every failed episode of one committed run, or by default of the merged TaskDesk runs the README's model table shows."""
    dirs = run_dirs(root)
    if run_id is None:
        from .report import record_run

        merged = record_run(root)
        if merged is None:
            raise SystemExit("no committed TaskDesk run under results/record/")
        run_ids, cells = merged["run_ids"], merged["cells"]
    else:
        run_ids, cells = [run_id], None
    dirs = [d for d in dirs if d.parent.name in run_ids]
    names_by_shape: dict[str, set[str]] = {}
    rows: list[dict[str, Any]] = []
    for d in dirs:
        meta = json.loads((d / "state.json").read_text())["meta"]
        if meta.get("api", "taskdesk") != "taskdesk":
            raise SystemExit(f"{d}: the taxonomy replays TaskDesk runs only, not {meta['api']}")
        for key, (ep, msgs) in failed_transcripts(d).items():
            shape = key.split("|")[1]
            if cells is not None and cells.get(f"{meta['model']}|{meta.get('seed')}|{shape}") != d.parent.name:
                continue
            if shape not in names_by_shape:
                with TaskDeskServer() as server:
                    names_by_shape[shape] = {t["name"] for t in open_session(shape, server.url, "inprocess").list_tools()}
            tags = tag(msgs, ep, names_by_shape[shape])
            rows.append({"run": d.name, "model": meta["model"], "seed": meta.get("seed"), "task": key.split("|")[0], "shape": shape,
                         "primary": tags[0], "tags": tags, "reasons": ep["reasons"][:3], "tool_calls": ep["tool_calls"],
                         "transcript": msgs})
    return {"run_id": run_ids[-1], "run_ids": run_ids, "order": list(ORDER), "definitions": DEFINITIONS, "episodes": rows}


def table(data: dict[str, Any]) -> str:
    """Markdown table: primary tag counts per shape, plus totals."""
    shapes = sorted({r["shape"] for r in data["episodes"]})
    counts = Counter((r["primary"], r["shape"]) for r in data["episodes"])
    total = Counter(r["shape"] for r in data["episodes"])
    head = "| Primary tag | " + " | ".join(f"Shape {s}" for s in shapes) + " | All |"
    lines = [head, "|" + " --- |" * (len(shapes) + 2)]
    for t in ORDER:
        n = sum(counts[t, s] for s in shapes)
        if n:
            lines.append(f"| {t} | " + " | ".join(str(counts[t, s]) for s in shapes) + f" | {n} |")
    lines.append("| failed episodes | " + " | ".join(str(total[s]) for s in shapes) + f" | {sum(total.values())} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--out", default="results/taxonomy.json")
    a = ap.parse_args(argv)
    data = build(Path.cwd(), a.run_id)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    blob = json.dumps(data, indent=1, sort_keys=True).encode()
    out.with_suffix(".json.gz").write_bytes(gzip.compress(blob, mtime=0))
    summary = {k: v for k, v in data.items() if k != "episodes"}
    summary["episodes"] = [{k: v for k, v in r.items() if k != "transcript"} for r in data["episodes"]]
    out.write_text(json.dumps(summary, indent=1, sort_keys=True))
    print(table(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
