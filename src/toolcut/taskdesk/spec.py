"""TaskDesk as an OpenAPI 3 document, built from OPS. `toolcut export-openapi` writes it, so `toolcut audit` and
outside tools can read TaskDesk the same way they read any other API."""

from __future__ import annotations

from typing import Any

from .ops import OPS, Param

_TYPES: dict[str, dict[str, Any]] = {"integer": {"type": "integer"}, "string": {"type": "string"}, "boolean": {"type": "boolean"},
          "date": {"type": "string", "format": "date"}, "integer_or_null": {"type": "integer", "nullable": True}}


def _schema(p: Param) -> dict[str, Any]:
    s = dict(_TYPES[p.type])
    if p.enum:
        s["enum"] = list(p.enum)
    if p.description:
        s["description"] = p.description
    return s


def openapi_spec(version: str = "") -> dict[str, Any]:
    from .. import __version__

    paths: dict[str, dict[str, Any]] = {}
    for op in OPS:
        params = [{"name": p.name, "in": p.where, "required": p.required or p.where == "path", "schema": _schema(p),
                   **({"description": p.description} if p.description else {})} for p in op.params if p.where in ("path", "query")]
        body = [p for p in op.params if p.where == "body"]
        entry: dict[str, Any] = {"operationId": op.name, "summary": op.summary, "responses": {"200": {"description": "OK"}}}
        if params:
            entry["parameters"] = params
        if body:
            schema = {"type": "object", "properties": {p.name: _schema(p) for p in body}}
            need = [p.name for p in body if p.required]
            if need:
                schema["required"] = need
            entry["requestBody"] = {"required": bool(need), "content": {"application/json": {"schema": schema}}}
        paths.setdefault(op.path, {})[op.method.lower()] = entry
    return {"openapi": "3.0.3", "info": {"title": "TaskDesk", "version": version or __version__,
                                         "description": "The fake project tracker that toolcut benchmarks on."}, "paths": paths}
