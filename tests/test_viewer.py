"""docs/viewer: the side-by-side transcript viewer reads real, committed transcripts and never renders them as HTML."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "docs" / "viewer" / "data.json").read_text(encoding="utf-8"))


def test_every_model_task_and_shape_is_there():
    tasks = [t["id"] for t in DATA["tasks"]]
    assert len(tasks) == 40 and len(DATA["meta"]["models"]) >= 2
    for model in DATA["meta"]["models"]:
        for task in tasks:
            assert set(DATA["episodes"][model][task]) == set(DATA["shapes"]), (model, task)


def test_outcomes_match_the_committed_state_files():
    seed = DATA["meta"]["seed"]
    checked = 0
    for run_id in DATA["meta"]["run_ids"]:
        for state in (ROOT / "results" / "record" / run_id).glob("*/state.json"):
            s = json.loads(state.read_text())
            if s["meta"].get("seed") != seed:
                continue
            for key, item in s["items"].items():
                task, shape = key.split("|")[:2]
                ep = DATA["episodes"][s["meta"]["model"]][task][shape]
                if ep["run"] == run_id:
                    assert ep["passed"] == item["episode"]["passed"] and ep["tool_calls"] == item["episode"]["tool_calls"]
                    checked += 1
    assert checked == sum(len(t) for m in DATA["episodes"].values() for t in m.values())


def test_page_uses_text_only():
    html = (ROOT / "docs" / "viewer" / "index.html").read_text()
    assert "innerHTML" not in html and "outerHTML" not in html and "insertAdjacentHTML" not in html and "eval(" not in html
    assert "textContent" in html and 'fetch("data.json")' in html
    assert "<script src" not in html  # no outside script
