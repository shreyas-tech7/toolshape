"""Read record/request.json and print the job matrix for the record workflow.

    python -m toolcut.record_request --request record/request.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from .apis import API_NAMES, shape_keys
from .apis import tasks as api_tasks

RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,39}$")
TAG = re.compile(r"^[A-Za-z0-9._:-]{1,60}$")
FAMILY = re.compile(r"^[a-z0-9]{1,20}$")


def pick_tasks(spec: Any, api: str = "taskdesk") -> list[str]:
    """All task ids, an explicit list, or N ids taken round-robin over the categories in task order."""
    items = list(api_tasks(api).values())
    ids = [t.id for t in items]
    if spec == "all":
        return ids
    if isinstance(spec, list):
        unknown = [i for i in spec if i not in ids]
        if not spec or unknown:
            raise ValueError(f"unknown or empty task list: {unknown or spec}")
        return list(spec)
    if isinstance(spec, int) and not isinstance(spec, bool) and 1 <= spec <= len(ids):
        by_cat: dict[str, list[str]] = {}
        for t in items:
            by_cat.setdefault(t.category, []).append(t.id)
        rounds = max(len(v) for v in by_cat.values())
        order = [v[r] for r in range(rounds) for v in by_cat.values() if r < len(v)]
        chosen = set(order[:spec])
        return [i for i in ids if i in chosen]
    raise ValueError(f"tasks must be 'all', a list of ids or a count from 1 to {len(ids)}, got {spec!r}")


def validate(req: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(req.get("run_id"), str) or not RUN_ID.match(req["run_id"]):
        raise ValueError("run_id must be 1 to 40 letters, digits, dots, dashes or underscores and start with a letter or digit")
    models = req.get("models")
    if not isinstance(models, list) or not models:
        raise ValueError("models must be a non-empty list")
    for m in models:
        if not (isinstance(m, dict) and TAG.match(str(m.get("tag", ""))) and FAMILY.match(str(m.get("family", "")))):
            raise ValueError(f"bad model entry: {m!r}")
    seeds = req.get("seeds")
    if not isinstance(seeds, list) or not seeds or not all(isinstance(s, int) and not isinstance(s, bool) for s in seeds):
        raise ValueError("seeds must be a non-empty list of integers")
    api = req.get("api", "taskdesk")
    if api not in API_NAMES:
        raise ValueError(f"api must be one of {', '.join(API_NAMES)}")
    shapes = req.get("shapes")
    if not isinstance(shapes, list) or not shapes or any(s not in shape_keys(api) for s in shapes):
        raise ValueError(f"shapes must be a non-empty list from {list(shape_keys(api))}")
    if len(set(seeds)) != len(seeds) or len(set(shapes)) != len(shapes):
        raise ValueError("seeds and shapes must not repeat")
    jobs = [f"{slug(m['tag'])}-s{seed}-{shape}" for m in models for seed in seeds for shape in shapes]
    if len(set(jobs)) != len(jobs):
        raise ValueError("two jobs would get the same name (a repeated model, or tags that differ only in punctuation)")
    if len(jobs) > 256:
        raise ValueError(f"{len(jobs)} jobs is more than the 256 a matrix allows")
    pick_tasks(req.get("tasks"), api)
    for key in ("max_turns", "num_ctx", "max_tokens"):
        if not isinstance(req.get(key), int) or isinstance(req.get(key), bool) or req[key] < 1:
            raise ValueError(f"{key} must be a positive integer")
    if not isinstance(req.get("temperature"), (int, float)) or isinstance(req.get("temperature"), bool) or req["temperature"] < 0:
        raise ValueError("temperature must be a number of 0 or more")
    return req


def slug(tag: str) -> str:
    return re.sub(r"[^A-Za-z0-9.]+", "-", tag).strip("-")


def build_matrix(req: dict[str, Any]) -> dict[str, Any]:
    validate(req)
    api = req.get("api", "taskdesk")
    tasks = " ".join(pick_tasks(req["tasks"], api))
    include = [{"model": m["tag"], "family": m["family"], "seed": seed, "shape": shape, "tasks": tasks, "slug": slug(m["tag"]),
                "name": f"{slug(m['tag'])}-s{seed}-{shape}"}
               for m in req["models"] for seed in req["seeds"] for shape in req["shapes"]]
    return {"run_id": req["run_id"], "api": api, "max_turns": req["max_turns"], "max_tokens": req["max_tokens"], "num_ctx": req["num_ctx"], "temperature": req["temperature"],
            "include": include}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--request", default="record/request.json")
    ap.add_argument("--results", help="results root, for example results/record. A run id that already has a folder there is refused")
    a = ap.parse_args(argv)
    try:
        matrix = build_matrix(json.loads(Path(a.request).read_text()))
        if a.results and (Path(a.results) / matrix["run_id"]).exists():
            raise ValueError(f"run {matrix['run_id']} is already recorded in {a.results}. Commit a new run_id to record again")
    except (ValueError, OSError) as e:
        print(f"bad request: {e}", file=sys.stderr)
        return 2
    print(json.dumps(matrix, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
