"""The APIs a run can target. TaskDesk is the hand-built one. Petstore comes from a public OpenAPI spec."""

from __future__ import annotations

from typing import Any

API_NAMES = ("taskdesk", "petstore")
PETSTORE_SHAPES = ("A", "C")


def check(api: str) -> str:
    if api not in API_NAMES:
        raise ValueError(f"unknown api {api!r}. Known: {', '.join(API_NAMES)}")
    return api


def shape_keys(api: str) -> tuple[str, ...]:
    from .shapes import SHAPES

    return tuple(sorted(SHAPES)) if check(api) == "taskdesk" else PETSTORE_SHAPES


def make_shape(key: str, api_url: str, api: str = "taskdesk") -> Any:
    from .shapes import SHAPES

    if check(api) == "taskdesk":
        return SHAPES[key](api_url)
    from .petstore import OPS
    from .shapes.spec_shapes import SpecShapeA, SpecShapeC

    if key == "A":
        return SpecShapeA(api_url, OPS, "Swagger Petstore")
    if key == "C":
        return SpecShapeC(api_url, OPS, "Swagger Petstore", "petstore", "petstore")
    raise ValueError(f"the petstore api has shapes {', '.join(PETSTORE_SHAPES)}, not {key}")


def server(api: str = "taskdesk") -> Any:
    if check(api) == "taskdesk":
        from .taskdesk.server import TaskDeskServer

        return TaskDeskServer()
    from .petstore.server import PetstoreServer

    return PetstoreServer()


def tasks(api: str = "taskdesk") -> dict[str, Any]:
    if check(api) == "taskdesk":
        from .tasks import TASKS_BY_ID

        return TASKS_BY_ID
    from .petstore.tasks import TASKS_BY_ID as PET

    return PET


def system_prompt(api: str = "taskdesk") -> str:
    if check(api) == "taskdesk":
        from .agent import SYSTEM

        return SYSTEM
    from .petstore.tasks import SYSTEM as PET

    return PET
