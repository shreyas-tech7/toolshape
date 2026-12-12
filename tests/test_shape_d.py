"""Shape D: built from the failure taxonomy of run full-1. Each change answers a tagged failure."""

import json
from pathlib import Path

from toolcut.shapes import SHAPES, ShapeB, ShapeD
from toolcut.shapes.shape_d import coerce

ROOT = Path(__file__).resolve().parent.parent


def test_d_is_registered_and_has_no_action_switch(api):
    assert SHAPES["D"] is ShapeD
    tools = ShapeD(api.url).tools()
    assert all("action" not in t["inputSchema"]["properties"] for t in tools)
    assert {t["name"] for t in tools} >= {"add_comment", "update_project", "list_users", "find_tasks", "update_tasks"}


def test_ids_as_strings_and_lists_as_json_text_are_accepted(api):
    """full-1, shape B: update_tasks got task_ids "[44]" and failed with 'task [: task_id must be an integer'."""
    assert ShapeB(api.url).call_tool("update_tasks", {"task_ids": "[44]", "priority": "high"}).is_error
    r = ShapeD(api.url).call_tool("update_tasks", {"task_ids": "[44]", "priority": "high"})
    assert not r.is_error and json.loads(r.text)["updated"][0]["priority"] == "high"
    assert not ShapeD(api.url).call_tool("get_task", {"task_id": "5"}).is_error
    assert coerce("7", {"type": "integer"}) == 7 and coerce(3, {"type": "array", "items": {"type": "integer"}}) == [3]
    assert coerce("1, 2", {"type": "array", "items": {"type": "integer"}}) == [1, 2]


def test_unknown_argument_names_the_ones_that_exist(api):
    """full-1, shape B: projects got new_name and failed with an unexpected keyword error. D uses new_name."""
    r = ShapeD(api.url).call_tool("update_project", {"project": "Ops", "name": "Operations"})
    assert r.is_error and "It takes: project, new_name" in r.text
    r = ShapeD(api.url).call_tool("update_project", {"project": "Ops", "new_name": "Operations"})
    assert not r.is_error and json.loads(r.text)["name"] == "Operations"


def test_missing_and_not_found_errors_say_what_to_do(api):
    """full-1, shapes A and B: 'user 123 not found' was the most common error. D points at the tool that lists users."""
    r = ShapeD(api.url).call_tool("get_user", {"user": 123})
    assert r.is_error and "Use list_users" in r.text
    r = ShapeD(api.url).call_tool("add_comment", {"task_id": 5, "body": "x"})
    assert r.is_error and "needs author" in r.text


def test_sizes_file_lists_d():
    sizes = json.loads((ROOT / "results" / "tool_sizes.json").read_text())["shapes"]
    assert sizes["D"]["tools"] == 21 and sizes["A"]["bytes"] > sizes["D"]["bytes"] > sizes["B"]["bytes"]
