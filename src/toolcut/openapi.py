"""Read an OpenAPI 3 spec into a flat operation list, and call those operations over HTTP.

Shapes A and C for a second API are generated from this list, and `toolcut audit` reads any spec
with it. Standard library only.

- Path and query parameters become arguments.
- A JSON request body that is an object becomes one argument per top-level property.
- A JSON request body that is an array becomes one argument named `body`.
- Other request bodies (files, forms) and header or cookie parameters are left out.
"""

from __future__ import annotations

import http.client
import json
import re
from dataclasses import dataclass
from urllib.parse import quote, urlencode, urlsplit

METHODS = ("get", "post", "put", "patch", "delete")


@dataclass(frozen=True)
class SpecParam:
    name: str
    where: str  # path | query | body | body_raw
    required: bool
    schema: dict
    description: str = ""


@dataclass(frozen=True)
class SpecOp:
    name: str
    method: str
    path: str
    summary: str
    params: tuple[SpecParam, ...]

    @property
    def writes(self) -> bool:
        return self.method != "GET"


def resolve(spec: dict, node, depth: int = 0):
    """Inline every local $ref. Stops at depth 8 so a self-referencing schema cannot loop."""
    if depth > 8:
        return {}
    if isinstance(node, dict):
        if "$ref" in node:
            ref = node["$ref"]
            if not ref.startswith("#/"):
                return {}
            target = spec
            for part in ref[2:].split("/"):
                target = target.get(part, {}) if isinstance(target, dict) else {}
            return resolve(spec, target, depth + 1)
        return {k: resolve(spec, v, depth + 1) for k, v in node.items() if k != "xml"}
    if isinstance(node, list):
        return [resolve(spec, v, depth + 1) for v in node]
    return node


def _deref(spec: dict, node):
    """Follow local $refs at the top of a node only (a $ref path item), leaving the rest for resolve."""
    for _ in range(8):
        if not (isinstance(node, dict) and isinstance(node.get("$ref"), str) and node["$ref"].startswith("#/")):
            return node
        target = spec
        for part in node["$ref"][2:].split("/"):
            target = target.get(part, {}) if isinstance(target, dict) else {}
        node = target
    return {}


_NAME = re.compile(r"[^A-Za-z0-9_]")


def op_name(method: str, path: str, operation: dict) -> str:
    name = operation.get("operationId") or f"{method}_{path}"
    return _NAME.sub("_", name).strip("_") or f"{method}_op"


def ops_from_spec(spec: dict) -> tuple[SpecOp, ...]:
    out = []
    paths = spec.get("paths") if isinstance(spec, dict) else None
    if not isinstance(paths, dict):
        raise ValueError("the spec has no paths object")
    for path, item in paths.items():
        item = _deref(spec, item)
        if not isinstance(item, dict):
            continue
        shared = item.get("parameters") or []
        for method in METHODS:
            operation = item.get(method)
            if not isinstance(operation, dict):
                continue
            params = []
            for p in shared + (operation.get("parameters") or []):
                p = resolve(spec, p)
                if isinstance(p, dict) and p.get("name") and p.get("in") in ("path", "query"):
                    params.append(SpecParam(p["name"], p["in"], bool(p.get("required") or p["in"] == "path"),
                                            p.get("schema") or {"type": "string"}, (p.get("description") or "").strip()))
            body = resolve(spec, ((operation.get("requestBody") or {}).get("content") or {}).get("application/json", {}).get("schema"))
            if isinstance(body, dict) and body:
                required = bool((operation.get("requestBody") or {}).get("required"))
                if body.get("type") == "array":
                    params.append(SpecParam("body", "body_raw", True, body, "The request body: a JSON array."))
                else:
                    need = set(body.get("required") or [])
                    taken = {q.name for q in params}
                    for name, schema in (body.get("properties") or {}).items():
                        if name not in taken:
                            params.append(SpecParam(name, "body", name in need and (required or bool(need)), schema,
                                                    (schema.get("description") or "").strip()))
            summary = (operation.get("summary") or operation.get("description") or "").strip()
            out.append(SpecOp(op_name(method, path, operation), method.upper(), path, summary, tuple(params)))
    return tuple(out)


def _clean(schema: dict) -> dict:
    """A JSON schema for a tool argument: drop OpenAPI-only keys."""
    if not isinstance(schema, dict):
        return {}
    drop = {"xml", "format", "example", "examples", "readOnly", "writeOnly", "deprecated", "externalDocs"}
    out = {k: (_clean(v) if isinstance(v, dict) else [_clean(x) for x in v] if k in ("allOf", "anyOf", "oneOf") else v)
           for k, v in schema.items() if k not in drop}
    if "properties" in out:
        out["properties"] = {k: _clean(v) for k, v in schema["properties"].items()}
    return out


def input_schema(op: SpecOp) -> dict:
    props = {}
    for p in op.params:
        s = _clean(p.schema)
        if p.description and "description" not in s:
            s["description"] = p.description
        props[p.name] = s
    return {"type": "object", "properties": props, "required": [p.name for p in op.params if p.required], "additionalProperties": False}


_PY = {"integer": "int", "number": "float", "string": "str", "boolean": "bool", "array": "list", "object": "dict"}


def signature(op: SpecOp, var: str) -> str:
    def t(p):
        return _PY.get(str(p.schema.get("type")), "dict")

    req = [f"{p.name}: {t(p)}" for p in op.params if p.required]
    opt = [f"{p.name}: {t(p)} | None = None" for p in op.params if not p.required]
    return f"{var}.{op.name}({', '.join(req + opt)})"


class ApiCallError(Exception):
    """The API answered with an error. status is the HTTP status."""

    def __init__(self, status: int, message: str):
        super().__init__(f"{status}: {message}")
        self.status = status
        self.message = message


def call(base_url: str, op: SpecOp, kwargs: dict, timeout: float = 10.0):
    known = {p.name for p in op.params}
    unknown = set(kwargs) - known
    if unknown:
        raise TypeError(f"{op.name}() got unexpected argument(s): {', '.join(sorted(unknown))}")
    path, query, body = op.path, [], {}
    raw = None
    for p in op.params:
        if kwargs.get(p.name) is None:
            if p.required:
                raise TypeError(f"{op.name}() missing required argument: {p.name}")
            continue
        v = kwargs[p.name]
        if p.where == "path":
            path = path.replace("{" + p.name + "}", quote(str(v), safe=""))
        elif p.where == "query":
            for item in v if isinstance(v, list) else [v]:
                query.append((p.name, str(item).lower() if isinstance(item, bool) else item))
        elif p.where == "body_raw":
            raw = v
        else:
            body[p.name] = v
    if query:
        path += "?" + urlencode(query)
    url = urlsplit(base_url)
    conn = http.client.HTTPConnection(url.hostname, url.port, timeout=timeout)
    try:
        payload_in = raw if raw is not None else body
        data = json.dumps(payload_in).encode() if op.method in ("POST", "PUT", "PATCH") and (raw is not None or body) else None
        conn.request(op.method, path, body=data, headers={"Content-Type": "application/json"} if data is not None else {})
        resp = conn.getresponse()
        text = resp.read()
    finally:
        conn.close()
    try:
        payload = json.loads(text or b"null")
    except json.JSONDecodeError:
        payload = text.decode(errors="replace")
    if resp.status >= 400:
        raise ApiCallError(resp.status, payload.get("error", "error") if isinstance(payload, dict) else str(payload))
    return payload


class SpecClient:
    """A client with one method per operation. Example: SpecClient(url, ops).getPetById(petId=10)."""

    def __init__(self, base_url: str, ops: tuple[SpecOp, ...]):
        self.base_url = base_url
        self.ops = {op.name: op for op in ops}

    def call(self, name: str, args: dict):
        op = self.ops.get(name)
        if op is None:
            raise ApiCallError(404, f"unknown operation {name}")
        return call(self.base_url, op, args)

    def __getattr__(self, name: str):
        if name.startswith("_") or name not in self.__dict__.get("ops", {}):
            raise AttributeError(name)

        def method(**kwargs):
            return self.call(name, kwargs)

        return method
