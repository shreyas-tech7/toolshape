"""Scripted agents that need no model.

- oracle: runs the task's plan from toolcut.solutions through the shape's own tools.
- noop: does nothing.
- swap: runs the plan of the next task (t40 runs t01's plan).

The oracle must pass every task in every shape and both wrong agents must fail every task.
That is how we know the scorer can tell right from wrong.
"""

from __future__ import annotations

import inspect
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import solutions
from .sessions import Session
from .shapes import ToolResult
from .taskdesk.client import TaskDeskError
from .tasks import TASKS, Task

HELPERS_SOURCE = (Path(__file__).parent / "oracle_helpers.py").read_text()


def _parse(result: ToolResult) -> Any:
    if result.is_error:
        try:
            err = json.loads(result.text)
            raise TaskDeskError(int(err.get("status", 400)), err.get("error", result.text))
        except (json.JSONDecodeError, AttributeError):
            raise TaskDeskError(400, result.text) from None
    return json.loads(result.text)


class ToolProxy:
    """Looks like the typed client, but each method call goes through shape A's tools."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def __getattr__(self, op_name: str) -> Callable[..., Any]:
        def call(**kwargs: Any) -> Any:
            return _parse(self.session.call(op_name, kwargs))

        return call


def helpers_for_shape_a(session: Session) -> Any:
    namespace: dict[str, Any] = {"taskdesk": ToolProxy(session)}
    exec(compile(HELPERS_SOURCE, "oracle_helpers.py", "exec"), namespace)  # noqa: S102 - our own file
    return namespace["H"]


class HB:
    """The same helper interface, built on shape B's task-sized tools."""

    def __init__(self, session: Session) -> None:
        self.s = session

    def _t(self, tool: str, **args: Any) -> Any:
        return _parse(self.s.call(tool, {k: v for k, v in args.items() if v is not None}))

    def user(self, name: str) -> Any:
        return self._t("users", action="get", user=name)

    def users(self) -> Any:
        return self._t("users", action="list")["items"]

    def project(self, name: str) -> Any:
        return self._t("projects", action="get", project=name)

    def projects(self) -> Any:
        return self._t("projects", action="list")["items"]

    def tasks(self, project_id: str | None = None, assignee_id: str | None = None, **filters: Any) -> Any:
        return self._t("find_tasks", project=project_id, assignee=assignee_id, **filters)["tasks"]

    def overdue(self, **filters: Any) -> Any:
        return self.tasks(overdue=True, **filters)

    def search(self, text: str) -> Any:
        return self.tasks(text=text)

    def task(self, task_id: str) -> Any:
        return self._t("get_task_details", task_id=task_id)

    def comments(self, task_id: str) -> Any:
        return self._t("comments", action="list", task_id=task_id)["items"]

    def all_comments(self) -> Any:
        out: list[Any] = []
        for t in self.tasks():
            out += self.comments(t["id"])
        return out

    def members(self, project_id: str) -> Any:
        return [u["id"] for u in self._t("projects", action="members", project=project_id)["items"]]

    def update(self, task_id: str, **fields: Any) -> Any:
        return self._t("update_tasks", task_ids=[task_id], **fields)

    def assign(self, task_id: str, user_id: str | None) -> Any:
        return self._t("update_tasks", task_ids=[task_id], assignee="none" if user_id is None else user_id)

    def label(self, task_id: str, label: str) -> Any:
        return self._t("update_tasks", task_ids=[task_id], add_labels=[label])

    def unlabel(self, task_id: str, label: str) -> Any:
        return self._t("update_tasks", task_ids=[task_id], remove_labels=[label])

    def update_many(self, task_ids: Any, assignee: Any = -1, add_label: str | None = None, remove_label: str | None = None,
                    **fields: Any) -> Any:
        if not task_ids:
            return None
        if assignee != -1:
            fields["assignee"] = "none" if assignee is None else assignee
        return self._t("update_tasks", task_ids=list(task_ids), add_labels=[add_label] if add_label else None,
                       remove_labels=[remove_label] if remove_label else None, **fields)

    def comment(self, task_id: str, body: str, author_id: str) -> Any:
        return self._t("comments", action="add", task_id=task_id, body=body, author=author_id)

    def edit_comment(self, comment_id: str, body: str) -> Any:
        return self._t("comments", action="edit", comment_id=comment_id, body=body)

    def delete_comment(self, comment_id: str) -> Any:
        return self._t("comments", action="delete", comment_id=comment_id)

    def delete_task(self, task_id: str) -> Any:
        return self._t("delete_tasks", task_ids=[task_id])

    def create_task(self, project_id: str, title: str, labels: Any = (), assignee_id: str | None = None, **fields: Any) -> Any:
        return self._t("create_task", project=project_id, title=title, assignee=assignee_id, labels=list(labels) or None, **fields)

    def add_member(self, project_id: str, user_id: str) -> Any:
        return self._t("projects", action="add_member", project=project_id, user=user_id)

    def create_project(self, name: str, owner_id: str, **fields: Any) -> Any:
        return self._t("projects", action="create", name=name, owner=owner_id, **fields)

    def update_project(self, project_id: str, owner_id: str | None = None, **fields: Any) -> Any:
        return self._t("projects", action="update", project=project_id, owner=owner_id, **fields)

    def archive(self, project_id: str) -> Any:
        return self._t("projects", action="archive", project=project_id)

    def create_user(self, name: str, email: str, **fields: Any) -> Any:
        return self._t("users", action="create", name=name, email=email, **fields)

    def update_user(self, user_id: str, **fields: Any) -> Any:
        return self._t("users", action="update", user=user_id, **fields)

    def deactivate(self, user_id: str) -> Any:
        return self._t("users", action="deactivate", user=user_id)


class HD(HB):
    """Shape B's helpers with each action-switch call sent to shape D's one-job tool."""

    ACTIONS: dict[tuple[str, str], str] = {("comments", "list"): "list_comments", ("comments", "add"): "add_comment", ("comments", "edit"): "edit_comment",
               ("comments", "delete"): "delete_comment", ("projects", "list"): "list_projects", ("projects", "get"): "get_project",
               ("projects", "members"): "list_project_members", ("projects", "create"): "create_project",
               ("projects", "update"): "update_project", ("projects", "archive"): "archive_project",
               ("projects", "add_member"): "add_project_member", ("users", "list"): "list_users", ("users", "get"): "get_user",
               ("users", "create"): "create_user", ("users", "update"): "update_user", ("users", "deactivate"): "deactivate_user"}

    def _t(self, tool: str, **args: Any) -> Any:
        if tool == "get_task_details":
            tool = "get_task"
        elif "action" in args:
            tool = self.ACTIONS[tool, args.pop("action")]
            if tool in ("update_project", "update_user") and "name" in args:
                args["new_name"] = args.pop("name")
        return super()._t(tool, **args)


def shape_c_script(task_id: str) -> str:
    """The run_code script for shape C: the helper source, the plan, and one call."""
    plan = inspect.getsource(getattr(solutions, task_id))
    body = HELPERS_SOURCE.split('"""', 2)[2]  # drop the module docstring and the ruff line
    return f"{body.strip()}\n\n\n{plan.strip()}\n\n\n{task_id}(H)\nprint(\"done\")\n"


def petstore_script(task_id: str) -> str:
    """The run_code script for a Petstore task in shape C: the plan's helpers, the plan, and one call."""
    from .petstore import solutions as pet

    src = inspect.getsource(pet.find_pet) + "\n\n" + inspect.getsource(getattr(pet, task_id))
    return f"{src.strip()}\n\n\n{task_id}(petstore)\nprint(\"done\")\n"


def run_petstore_plan(plan_id: str, shape_key: str, session: Session) -> None:
    from .petstore import solutions as pet

    if shape_key == "A":
        getattr(pet, plan_id)(ToolProxy(session))
    elif shape_key == "C":
        session.call("search_api", {"query": "*"})
        result = session.call("run_code", {"code": petstore_script(plan_id)})
        if result.is_error or not result.text.strip().endswith("done"):
            raise RuntimeError(f"run_code failed: {result.text[-500:]}")
    else:
        raise ValueError(f"unknown petstore shape {shape_key}")


def run_plan(plan_id: str, shape_key: str, session: Session, api: str = "taskdesk") -> None:
    """Run one task's plan through a shape. Raises if a tool call fails."""
    if api == "petstore":
        run_petstore_plan(plan_id, shape_key, session)
        return
    if shape_key == "A":
        getattr(solutions, plan_id)(helpers_for_shape_a(session))
    elif shape_key == "B":
        getattr(solutions, plan_id)(HB(session))
    elif shape_key == "D":
        getattr(solutions, plan_id)(HD(session))
    elif shape_key == "C":
        session.call("search_api", {"query": "*"})
        result = session.call("run_code", {"code": shape_c_script(plan_id)})
        if result.is_error or not result.text.strip().endswith("done"):
            raise RuntimeError(f"run_code failed: {result.text[-500:]}")
    else:
        raise ValueError(f"unknown shape {shape_key}")


def plan_for(agent: str, task: Task, api: str = "taskdesk") -> str | None:
    if agent == "oracle":
        return task.id
    if agent == "noop":
        return None
    if agent == "swap":
        from .apis import tasks

        ids = [t.id for t in TASKS] if api == "taskdesk" else list(tasks(api))
        return ids[(ids.index(task.id) + 1) % len(ids)]
    raise ValueError(f"unknown agent {agent}")
