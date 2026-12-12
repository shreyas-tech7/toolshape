"""Shape D: shape B's task-sized tools, reshaped by the failure taxonomy of the first real run.

What the failed real episodes showed, and what D changes:

- B's action-switch tools (comments, projects, users) drew "needs X" errors. D gives each action its own tool
  with its own required arguments.
- Models sent ids as strings ("13") and lists as JSON text ("[44]"). D accepts both.
- Models guessed argument names, most often new_name for a rename. D uses new_name, and an unknown argument
  gets an error that lists the arguments the tool takes.
- Models guessed ids (user 123). A not-found error in D names the tool that lists the real ones.

D reaches the same operations as A, B and C through shape B's code (tests/test_capability_matrix.py).
"""

from __future__ import annotations

import json
from typing import Any

from ..taskdesk.client import TaskDeskError
from ..taskdesk.ops import ROLES
from .shape_b import INT, REF, STR, ShapeB, _d, _obj
from .shape_b import TOOLS as B_TOOLS

_B = {t["name"]: t for t in B_TOOLS}
IDS = {"type": "array", "items": INT, "minItems": 1, "description": "One or more task ids."}
USER = _d(REF, "User name, email or id.")
PROJECT = _d(REF, "Project name or id.")

# tool name -> (description, input schema, shape B tool, fixed B arguments, D argument -> B argument)
SPEC: dict[str, tuple[str, dict[str, Any], str, dict[str, Any], dict[str, Any]]] = {
    "find_tasks": (_B["find_tasks"]["description"], _B["find_tasks"]["inputSchema"], "find_tasks", {}, {}),
    "get_task": ("Get one task with its description, project, assignee and all comments.", _obj({"task_id": INT}, ["task_id"]),
                 "get_task_details", {}, {}),
    "create_task": (_B["create_task"]["description"], _B["create_task"]["inputSchema"], "create_task", {}, {}),
    "update_tasks": (_B["update_tasks"]["description"], {**_B["update_tasks"]["inputSchema"], "properties": {
        **_B["update_tasks"]["inputSchema"]["properties"], "task_ids": IDS}}, "update_tasks", {}, {}),
    "delete_tasks": ("Delete one or more tasks and their comments.", _obj({"task_ids": IDS}, ["task_ids"]), "delete_tasks", {}, {}),
    "list_comments": ("List a task's comments, oldest first.", _obj({"task_id": INT}, ["task_id"]), "comments", {"action": "list"}, {}),
    "add_comment": ("Add a comment to a task.", _obj({"task_id": INT, "author": USER, "body": STR}, ["task_id", "author", "body"]),
                    "comments", {"action": "add"}, {}),
    "edit_comment": ("Change a comment's text.", _obj({"comment_id": INT, "body": STR}, ["comment_id", "body"]), "comments", {"action": "edit"}, {}),
    "delete_comment": ("Delete a comment.", _obj({"comment_id": INT}, ["comment_id"]), "comments", {"action": "delete"}, {}),
    "list_projects": ("List projects.", _obj({"status": {"type": "string", "enum": ["active", "archived"]}}), "projects", {"action": "list"}, {}),
    "get_project": ("Get one project.", _obj({"project": PROJECT}, ["project"]), "projects", {"action": "get"}, {}),
    "list_project_members": ("List the members of a project.", _obj({"project": PROJECT}, ["project"]), "projects", {"action": "members"}, {}),
    "create_project": ("Create a project. The owner becomes its first member.", _obj({"name": STR, "owner": USER, "description": STR}, ["name", "owner"]),
                       "projects", {"action": "create"}, {}),
    "update_project": ("Rename a project or change its description or owner.",
                       _obj({"project": PROJECT, "new_name": STR, "description": STR, "owner": USER}, ["project"]),
                       "projects", {"action": "update"}, {"new_name": "name"}),
    "archive_project": ("Archive a project. Archived projects take no new tasks.", _obj({"project": PROJECT}, ["project"]), "projects", {"action": "archive"}, {}),
    "add_project_member": ("Add a user to a project.", _obj({"project": PROJECT, "user": USER}, ["project", "user"]), "projects", {"action": "add_member"}, {}),
    "list_users": ("List users.", _obj({"active": _d({"type": "boolean"}, "Only active (true) or only deactivated (false) users.")}), "users", {"action": "list"}, {}),
    "get_user": ("Get one user.", _obj({"user": USER}, ["user"]), "users", {"action": "get"}, {}),
    "create_user": ("Create a user.", _obj({"name": STR, "email": STR, "role": {"type": "string", "enum": ROLES}}, ["name", "email"]), "users", {"action": "create"}, {}),
    "update_user": ("Rename a user or change their email or role.", _obj({"user": USER, "new_name": STR, "email": STR, "role": {"type": "string", "enum": ROLES}}, ["user"]),
                    "users", {"action": "update"}, {"new_name": "name"}),
    "deactivate_user": ("Deactivate a user. Deactivated users cannot be assigned tasks.", _obj({"user": USER}, ["user"]), "users", {"action": "deactivate"}, {}),
}
TOOLS = [{"name": n, "description": d, "inputSchema": s} for n, (d, s, *_rest) in SPEC.items()]
LOOKUP = {"user": "list_users", "project": "list_projects", "task": "find_tasks", "comment": "list_comments"}


def _int(v: Any) -> Any:
    if isinstance(v, str) and v.strip().lstrip("-").isdigit():
        return int(v.strip())
    return v


def coerce(value: Any, schema: dict[str, Any]) -> Any:
    """Forgive the two type slips the real runs showed most: an integer as a string, a list as JSON text or a single value."""
    t = schema.get("type")
    if t == "integer":
        return _int(value)
    if t == "array":
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except json.JSONDecodeError:
                value = [p for p in value.split(",") if p.strip()]
        if not isinstance(value, list):
            value = [value]
        return [coerce(v, schema.get("items", {})) for v in value]
    return value


class ShapeD(ShapeB):
    key = "D"
    title = "Task tools, one job each"

    def tools(self) -> list[dict[str, Any]]:
        return TOOLS

    def dispatch(self, name: str, args: dict[str, Any]) -> object:
        _desc, schema, b_tool, fixed, rename = SPEC[name]
        props = schema["properties"]
        extra = sorted(set(args) - set(props))
        if extra:
            raise ValueError(f"{name} does not take {', '.join(extra)}. It takes: {', '.join(props)}")
        missing = [k for k in schema["required"] if args.get(k) is None]
        if missing:
            raise ValueError(f"{name} needs {', '.join(missing)}")
        b_args = {rename.get(k, k): coerce(v, props[k]) for k, v in args.items()}
        try:
            return getattr(self, "t_" + b_tool)(**fixed, **b_args)
        except TaskDeskError as e:
            if e.status == 404:
                hint = next((tool for word, tool in LOOKUP.items() if e.message.startswith(word) or f": {word}" in e.message), None)
                if hint:
                    raise TaskDeskError(404, f"{e.message}. Use {hint} to see what exists") from None
            raise
