"""The tool shapes. Each one exposes the same TaskDesk capabilities with a different tool design.
Shape D was added in v0.2 from the failure taxonomy of the first real run."""

from .base import Shape, ToolResult
from .shape_a import ShapeA
from .shape_b import ShapeB
from .shape_c import ShapeC
from .shape_d import ShapeD

SHAPES = {"A": ShapeA, "B": ShapeB, "C": ShapeC, "D": ShapeD}


def make_shape(key: str, api_url: str) -> Shape:
    return SHAPES[key](api_url)


__all__ = ["SHAPES", "Shape", "ShapeA", "ShapeB", "ShapeC", "ShapeD", "ToolResult", "make_shape"]
