"""Write docs/viewer/data.json: real transcripts of one seed, every task, model and shape, replayed offline from the
committed record caches. docs/viewer/index.html shows them side by side.

    python scripts/make_viewer.py           # write
    python scripts/make_viewer.py --check   # fail if the committed file differs

Model text is untrusted. The page puts it in the DOM with textContent only.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "viewer" / "data.json"
SEED = 1
CUT = 700


def _clip(text: str) -> str:
    text = str(text or "")
    return text if len(text) <= CUT else text[:CUT] + f" ... ({len(text) - CUT:,} more characters)"


def _messages(msgs: list[dict]) -> list[dict]:
    out = []
    for m in msgs:
        role = m.get("role")
        if role == "system":
            continue
        item = {"role": role, "text": _clip(m.get("content") or "")}
        calls = [{"name": str((c.get("function") or {}).get("name", "")), "args": _clip((c.get("function") or {}).get("arguments") or "")}
                 for c in m.get("tool_calls") or []]
        if calls:
            item["calls"] = calls
        if role == "tool":
            item["error"] = item["text"].startswith("ERROR")
        out.append(item)
    return out


def build() -> dict:
    sys.path.insert(0, str(ROOT / "src"))
    from toolcut.report import SHAPE_NAMES, record_run
    from toolcut.tasks import TASKS
    from toolcut.taxonomy import replay_transcripts

    run = record_run(ROOT)
    if run is None:
        raise SystemExit("no committed run under results/record/")
    episodes: dict = {}
    models = set()
    for run_id in run["run_ids"]:
        for d in sorted((ROOT / "results" / "record" / run_id).glob("*/state.json")):
            meta = json.loads(d.read_text())["meta"]
            if meta.get("seed") != SEED:
                continue

            def keep(key, _ep, meta=meta, run_id=run_id):
                return run["cells"].get(f"{meta['model']}|{meta.get('seed')}|{key.split('|')[1]}") == run_id

            for key, (ep, msgs) in replay_transcripts(d.parent, keep).items():
                task, shape = key.split("|")[:2]
                models.add(meta["model"])
                episodes.setdefault(meta["model"], {}).setdefault(task, {})[shape] = {
                    "passed": ep["passed"], "reasons": ep["reasons"][:3], "tool_calls": ep["tool_calls"],
                    "input_tokens": ep["extra"].get("prompt_tokens"), "run": run_id, "messages": _messages(msgs)}
    shapes = sorted({s for m in episodes.values() for t in m.values() for s in t})
    return {"meta": {"run_ids": run["run_ids"], "seed": SEED, "models": sorted(models), "made_by": "scripts/make_viewer.py",
                     "note": f"Tool results and replies longer than {CUT} characters are cut. The system prompt and tool list are left out."},
            "shapes": {k: SHAPE_NAMES[k] for k in shapes},
            "tasks": [{"id": t.id, "category": t.category, "prompt": t.prompt} for t in TASKS],
            "episodes": episodes}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    text = json.dumps(build(), separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n"
    if a.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            print("docs/viewer/data.json is out of date. Run python scripts/make_viewer.py")
            return 1
        print("viewer data matches the committed runs")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({len(text.encode()):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
