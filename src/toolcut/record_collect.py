"""Merge the shard folders of a record run into results/record/<run_id>/.

    python -m toolcut.record_collect --shards DIR --matrix FILE --out results/record/<run_id>

Each shard folder is one job's run folder (state.json, fixtures/) plus job.json, tail.log and
ollama_version.txt. A missing or failed shard is recorded in status.json. It never stops the merge.
"""

from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path
from typing import Any

from .bundle import pack_fixtures


def _read(path: Path) -> str:
    return path.read_text().strip() if path.is_file() else ""


def collect(shards: Path, out: Path, matrix: dict[str, Any], now: str | None = None) -> dict[str, Any]:
    out.mkdir(parents=True, exist_ok=True)
    jobs: list[Any] = []
    groups: dict[str, Any] = {}
    warnings: list[Any] = []
    for j in matrix["include"]:
        name = j["name"]
        d = shards / f"shard-{name}"
        if not (d / "state.json").is_file():
            jobs.append({"name": name, "result": "missing", "done": 0, "failed": 0, "pending": 0, "tail": _read(d / "tail.log")})
            continue
        state = json.loads((d / "state.json").read_text())
        counts = {k: sum(it["status"] == k for it in state["items"].values()) for k in ("done", "failed", "pending")}
        result = json.loads((d / "job.json").read_text()).get("result", "unknown") if (d / "job.json").is_file() else "unknown"
        job = {"name": name, "result": result, **counts, "ollama": _read(d / "ollama_version.txt")}
        if result != "success":
            job["tail"] = "\n".join(_read(d / "tail.log").splitlines()[-50:])
        jobs.append(job)
        groups.setdefault(name.rsplit("-", 1)[0], []).append((d, state))
    for group, parts in groups.items():
        meta, items = dict(parts[0][1]["meta"]), {}
        if len({p[1]["meta"].get("model_digest") for p in parts}) > 1:
            warnings.append(f"{group}: shards pulled different model digests")
        dest = out / group
        if (dest / "fixtures").exists():
            shutil.rmtree(dest / "fixtures")
        (dest / "fixtures").mkdir(parents=True)
        for d, state in parts:
            items.update(state["items"])
            for f in (d / "fixtures").glob("*.json"):
                shutil.copy(f, dest / "fixtures" / f.name)
        (dest / "state.json").write_text(json.dumps({"meta": meta, "items": items}, indent=1, sort_keys=True))
        pack_fixtures(dest)
    status = {"run_id": matrix["run_id"], "finished": now or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "expected": len(matrix["include"]), "missing": [j["name"] for j in jobs if j["result"] == "missing"], "jobs": jobs,
              "warnings": warnings}
    (out / "status.json").write_text(json.dumps(status, indent=1, sort_keys=True))
    return status


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--shards", required=True)
    ap.add_argument("--matrix", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    status = collect(Path(a.shards), Path(a.out), json.loads(Path(a.matrix).read_text()))
    print(f"{status['run_id']}: {status['expected'] - len(status['missing'])} of {status['expected']} shards, {len(status['warnings'])} warnings")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
