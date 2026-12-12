"""toolcut command line. Every results file and README table comes from one of these commands."""

from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from pathlib import Path
from typing import Any

from . import __version__
from .shapes import SHAPES

ROOT: Path | None = None  # tests set this. None means the current folder.


def _root() -> Path:
    return ROOT or Path.cwd()


def _today() -> str:
    return time.strftime("%Y-%m-%d", time.gmtime())


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")


def cmd_oracle(a: argparse.Namespace) -> int:
    from .harness import run_episode
    from .sessions import open_session
    from .taskdesk.db import SEED
    from .taskdesk.server import TaskDeskServer
    from .tasks import TASKS

    episodes: list[dict[str, Any]] = []
    with TaskDeskServer() as server:
        for shape in a.shapes:
            with open_session(shape, server.url, a.transport) as session:
                for agent in ("oracle", "noop", "swap"):
                    for t in TASKS:
                        ep = run_episode(server, session, t, shape, agent)
                        episodes.append(ep.as_dict())
            ok = sum(e["passed"] for e in episodes if e["shape"] == shape and e["agent"] == "oracle")
            bad = sum(e["passed"] for e in episodes if e["shape"] == shape and e["agent"] != "oracle")
            print(f"shape {shape}: oracle {ok}/{len(TASKS)}, wrong agents passed {bad}")
    meta = {"date": _today(), "seed": SEED, "transport": a.transport, "python": platform.python_version(), "tasks": len(TASKS)}
    _write_json(Path(a.out), {"meta": meta, "episodes": episodes})
    orc = [e for e in episodes if e["agent"] == "oracle"]
    wrong = [e for e in episodes if e["agent"] != "oracle"]
    good = all(e["passed"] for e in orc) and not any(e["passed"] for e in wrong)
    print(f"wrote {a.out}: {'all checks hold' if good else 'CHECK FAILED'}")
    return 0 if good else 1


def _tool_defs(shape: str, transport: str, url: str) -> list[dict[str, Any]]:
    from .sessions import open_session

    with open_session(shape, url, transport) as s:
        tools = s.list_tools()
    return [{"name": t["name"], "description": t.get("description", ""), "inputSchema": t["inputSchema"]} for t in tools]


def cmd_sizes(a: argparse.Namespace) -> int:
    from .report import est
    from .taskdesk.server import TaskDeskServer

    out: dict[str, Any] = {"meta": {"date": _today(), "transport": a.transport, "measure": "compact JSON of name, description and inputSchema"}, "shapes": {}}
    with TaskDeskServer() as server:
        for shape in sorted(SHAPES):
            defs = _tool_defs(shape, a.transport, server.url)
            n = len(json.dumps(defs, separators=(",", ":"), sort_keys=True).encode())
            out["shapes"][shape] = {"tools": len(defs), "bytes": n, "est_tokens": est(n)}
            print(f"shape {shape}: {len(defs)} tools, {n} bytes, about {est(n)} tokens")
    _write_json(Path(a.out), out)
    return 0


def cmd_export_tools(a: argparse.Namespace) -> int:
    from .taskdesk.server import TaskDeskServer

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with TaskDeskServer() as server:
        for shape in sorted(SHAPES):
            defs = _tool_defs(shape, "inprocess", server.url)
            _write_json(out / f"shape_{shape}.json", {"tools": defs})
            print(f"wrote {out / f'shape_{shape}.json'}")
    return 0


def cmd_scripted(a: argparse.Namespace) -> int:
    from .agent import HttpChat
    from .fake_provider import FakeProvider, oracle_traces
    from .runner import RunConfig, run

    run_dir = Path(a.run_dir)
    if a.fresh and run_dir.exists():
        import shutil

        if not (run_dir / "state.json").is_file() or run_dir.resolve() == Path.cwd().resolve():
            print(f"refusing to delete {run_dir}: it is not a run folder")
            return 2
        shutil.rmtree(run_dir)
    traces = oracle_traces()
    with FakeProvider(traces) as prov:
        cfg = RunConfig(Path(a.run_dir), model="fake-oracle-replay", provider_label="local fake endpoint", transport=a.transport,
                        max_turns=a.max_turns, shapes=tuple(sorted(SHAPES)))
        state = run(cfg, lambda: HttpChat(prov.url, cfg.model), log=(lambda *_: None))
    print(f"{a.run_dir}: {state.counts()}")
    return 0 if state.counts()["done"] == len(state.items) else 1


def cmd_record(a: argparse.Namespace) -> int:
    from urllib.parse import urlsplit

    from .agent import HttpChat, ollama_digest
    from .runner import RunConfig, run

    if not a.key_env and a.lane != "ollama":
        print("toolcut record: --key-env is required unless --lane ollama (a local server needs no key)", file=sys.stderr)
        raise SystemExit(2)
    from .apis import shape_keys, tasks

    extra: dict[str, Any] = {"task_ids": tuple(a.tasks) if a.tasks else tuple(tasks(a.api))}
    shapes = tuple(a.shapes) if a.shapes else (("A", "B", "C") if a.api == "taskdesk" else shape_keys(a.api))
    bad = [s for s in shapes if s not in shape_keys(a.api)]
    if bad:
        print(f"toolcut record: the {a.api} api has no shape {', '.join(bad)}", file=sys.stderr)
        raise SystemExit(2)
    local = urlsplit(a.base_url).hostname in ("127.0.0.1", "localhost")
    digest = ollama_digest(a.base_url, a.model) if local and a.lane == "ollama" else ""
    cfg = RunConfig(Path(a.run_dir), model=a.model, provider_label="ollama on the runner" if a.lane == "ollama" else a.base_url,
                    shapes=shapes, reps=a.reps, transport=a.transport, max_turns=a.max_turns, seed=a.seed,
                    temperature=a.temperature, num_ctx=a.num_ctx, max_tokens=a.max_tokens, model_digest=digest, lane=a.lane, api=a.api, **extra)
    state = run(cfg, lambda: HttpChat(a.base_url, a.model, key_env=a.key_env, wait=a.wait, timeout=a.request_timeout), limit=a.limit)
    print(f"{a.run_dir}: {state.counts()}")
    return 1 if state.counts()["failed"] else 0


def cmd_replay(a: argparse.Namespace) -> int:
    """Replay a recorded run from its fixtures into a fresh state file and compare outcomes."""
    from .bundle import unpack_fixtures
    from .runner import RunConfig, run

    src = Path(a.run_dir)
    meta = json.loads((src / "state.json").read_text())
    dst = Path(a.out)
    s, d = src.resolve(), dst.resolve()
    if s == d or s in d.parents or d in s.parents:
        print("--out must be a separate folder from --run-dir")
        return 2
    (dst / "state.json").unlink(missing_ok=True)
    unpack_fixtures(src, dst)
    keys = [k for k, it in meta["items"].items() if it["status"] == "done"]
    if a.tasks:
        want = {t.strip() for t in a.tasks.split(",") if t.strip()}
        unknown = sorted(want - {k.split("|")[0] for k in keys})
        if unknown or not want:
            print("no recorded items for: " + (", ".join(unknown) or "(empty list)"))
            return 2
        keys = [k for k in keys if k.split("|")[0] in want]
    cfg = RunConfig(dst, model=meta["meta"]["model"], mode="replay", task_ids=tuple(sorted({k.split("|")[0] for k in keys})),
                    shapes=tuple(sorted({k.split("|")[1] for k in keys})), reps=1 + max(int(k.split("|")[2]) for k in keys),
                    transport=meta["meta"]["transport"], max_turns=meta["meta"]["max_turns"], provider_label="replay of " + str(src),
                    seed=meta["meta"].get("seed"), temperature=meta["meta"].get("temperature", 0.0),
                    max_tokens=meta["meta"].get("max_tokens"), api=meta["meta"].get("api", "taskdesk"))
    state = run(cfg, log=(lambda *_: None))
    diff = [k for k in keys if state.items.get(k, {}).get("episode", {}).get("passed") != meta["items"][k]["episode"]["passed"]]
    if a.show:
        for k in sorted(keys):
            ep = state.items.get(k, {}).get("episode", {})
            task, shape, _rep = k.split("|")
            mark = "PASS" if ep.get("passed") else "FAIL"
            same = "same as recorded" if k not in diff else "DIFFERS from recorded"
            n = ep.get("tool_calls", 0)
            print(f"{task} shape {shape} seed {meta['meta'].get('seed')}: {mark}, {n} tool call{'' if n == 1 else 's'}, "
                  f"{ep.get('extra', {}).get('prompt_tokens', 0):,} input tokens, {same}")
    print(f"replayed {state.counts()['done']} items, {len(diff)} outcome differences")
    return 0 if not diff else 1


def cmd_report(a: argparse.Namespace) -> int:
    from .report import full_report

    Path(a.out).write_text(full_report(_root()))
    print(f"wrote {a.out}")
    return 0


GENERATED = ("README.md", "docs/rules.md", "docs/results.md")


def cmd_readme(a: argparse.Namespace) -> int:
    from .report import fill, sections, stale

    secs = sections(_root())
    if a.check:
        bad: list[str] = []
        for name in GENERATED:
            path = _root() / name
            if path.exists():
                bad += [f"{name} ({s})" for s in stale(path.read_text(), secs)]
            else:
                bad.append(f"{name} (missing)")
        if bad:
            print("Out of date: " + ", ".join(bad) + ". Run `toolcut readme`.")
            return 1
        print("README matches the results files")
        return 0
    for name in GENERATED:
        path = _root() / name
        if path.exists():
            path.write_text(fill(path.read_text(), secs))
    print("README tables rewritten from results files")
    return 0


def cmd_demo(a: argparse.Namespace) -> int:
    from .harness import run_episode
    from .sessions import open_session
    from .taskdesk.server import TaskDeskServer
    from .tasks import TASKS_BY_ID

    task = TASKS_BY_ID[a.task]
    print(f"task {task.id} ({task.category}): {task.prompt}\n")
    with TaskDeskServer() as server:
        for shape in sorted(SHAPES):
            with open_session(shape, server.url, a.transport) as s:
                ep = run_episode(server, s, task, shape, "oracle")
                print(f"shape {shape}: {'PASS' if ep.passed else 'FAIL'}, {ep.tool_calls} tool calls, {ep.api_calls} API requests, "
                      f"{ep.arg_bytes + ep.result_bytes} bytes through the tools")
                groups: list[list[Any]] = []
                for c in s.log:
                    if groups and groups[-1][0] == c.name:
                        groups[-1][1] += 1
                        groups[-1][2] += c.arg_bytes
                        groups[-1][3] += c.result_bytes
                    else:
                        groups.append([c.name, 1, c.arg_bytes, c.result_bytes])
                for name, n, ab, rb in groups:
                    times = f" x{n}" if n > 1 else ""
                    print(f"  {name}{times}: {ab} B in, {rb} B out")
    return 0


def cmd_audit(a: argparse.Namespace) -> int:
    from .audit import main as audit_main

    return audit_main([a.spec, "--context", str(a.context), *(["--json"] if a.json else []), *(["--results", a.results] if a.results else [])])


def cmd_export_openapi(a: argparse.Namespace) -> int:
    from .taskdesk.spec import openapi_spec

    _write_json(Path(a.out), openapi_spec())
    print(f"wrote {a.out}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """The toolcut command line. scripts/make_cli_reference.py writes docs/cli.md from it."""
    p = argparse.ArgumentParser(prog="toolcut", description="Compare MCP tool shapes over one fixed fake API.")
    p.add_argument("--version", action="version", version=f"toolcut {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    o = sub.add_parser("oracle", help="run the oracle and the wrong agents on every task and shape")
    o.add_argument("--transport", choices=["inprocess", "mcp"], default="mcp")
    o.add_argument("--shapes", nargs="+", default=sorted(SHAPES))
    o.add_argument("--out", default="results/oracle.json")
    o.set_defaults(fn=cmd_oracle)

    s = sub.add_parser("sizes", help="measure tool definition sizes per shape")
    s.add_argument("--transport", choices=["inprocess", "mcp"], default="mcp")
    s.add_argument("--out", default="results/tool_sizes.json")
    s.set_defaults(fn=cmd_sizes)

    e = sub.add_parser("export-tools", help="write each shape's tool list as JSON, for scanners")
    e.add_argument("--out", default="out/tools")
    e.set_defaults(fn=cmd_export_tools)

    sc = sub.add_parser("scripted", help="run the agent loop against a local fake endpoint that replays the oracle")
    sc.add_argument("--run-dir", default="runs/scripted")
    sc.add_argument("--transport", choices=["inprocess", "mcp"], default="inprocess")
    sc.add_argument("--max-turns", type=int, default=100)
    sc.add_argument("--fresh", action="store_true", help="delete the run folder first and record again")
    sc.set_defaults(fn=cmd_scripted)

    r = sub.add_parser("record", help="record a resumable run against an OpenAI-compatible endpoint")
    r.add_argument("--run-dir", default="runs/model")
    r.add_argument("--base-url", required=True, help="for example https://api.groq.com/openai/v1")
    r.add_argument("--model", required=True)
    r.add_argument("--key-env", default=None, help="name of the env var that holds this provider's key, for example GROQ_API_KEY. Not needed with --lane ollama")
    r.add_argument("--seed", type=int, default=None, help="sent as the seed of every request")
    r.add_argument("--temperature", type=float, default=0.0)
    r.add_argument("--num-ctx", type=int, default=None, help="context length the server was started with. A label only, a /v1 request cannot set it")
    r.add_argument("--max-tokens", type=int, default=None, help="cap on the tokens of each reply, sent with every request")
    r.add_argument("--request-timeout", type=float, default=120.0, help="seconds to wait for one reply. A CPU server needs more")
    r.add_argument("--lane", default="", help="label stored with the run, for example ollama")
    r.add_argument("--api", choices=["taskdesk", "petstore"], default="taskdesk", help="which fake API to run against")
    r.add_argument("--shapes", nargs="+", default=None, help="default: A B C for taskdesk, every shape for other apis")
    r.add_argument("--tasks", nargs="*")
    r.add_argument("--reps", type=int, default=1)
    r.add_argument("--transport", choices=["inprocess", "mcp"], default="mcp")
    r.add_argument("--max-turns", type=int, default=20)
    r.add_argument("--limit", type=int, help="stop after this many items (run again to resume)")
    r.add_argument("--wait", type=float, default=5.0, help="first wait in seconds after a 429")
    r.set_defaults(fn=cmd_record)

    rp = sub.add_parser("replay", help="replay a recorded run from its fixtures, offline")
    rp.add_argument("--run-dir", default="runs/scripted")
    rp.add_argument("--out", default="runs/scratch/replay")
    rp.add_argument("--tasks", help="comma separated task ids to replay (default: every recorded task)")
    rp.add_argument("--show", action="store_true", help="print one line per replayed episode")
    rp.set_defaults(fn=cmd_replay)

    rep = sub.add_parser("report", help="write docs/REPORT.md from the results files")
    rep.add_argument("--out", default="docs/REPORT.md")
    rep.set_defaults(fn=cmd_report)

    rd = sub.add_parser("readme", help="rewrite the README tables from the results files")
    rd.add_argument("--check", action="store_true", help="fail if the README differs from the results files")
    rd.set_defaults(fn=cmd_readme)

    d = sub.add_parser("demo", help="show one task solved in each shape")
    d.add_argument("--task", default="t07")
    d.add_argument("--transport", choices=["inprocess", "mcp"], default="mcp")
    d.set_defaults(fn=cmd_demo)

    au = sub.add_parser("audit", help="read an OpenAPI 3 spec: tool list sizes, likely failure risks and a suggested shape")
    au.add_argument("spec", help="path to an OpenAPI 3 JSON file")
    au.add_argument("--context", type=int, default=32768, help="the model's context window in tokens")
    au.add_argument("--json", action="store_true", help="print JSON instead of text")
    au.add_argument("--results", default=None, help="folder that holds this repo's results/ (default: the current folder)")
    au.set_defaults(fn=cmd_audit)

    eo = sub.add_parser("export-openapi", help="write TaskDesk as an OpenAPI 3 JSON file")
    eo.add_argument("--out", default="out/taskdesk-openapi.json")
    eo.set_defaults(fn=cmd_export_openapi)
    return p


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    return int(a.fn(a))


if __name__ == "__main__":
    sys.exit(main())
