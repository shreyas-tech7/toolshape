"""Shapes A and C generated from an OpenAPI spec (here the Petstore). Nothing in them is written for one API:
the tool list, the schemas and the search index all come from toolcut.openapi.ops_from_spec."""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

from ..openapi import SpecClient, SpecOp, input_schema, signature
from ..sandbox import ALLOWED_IMPORTS, DEFAULT_TIMEOUT, run_code
from .base import Shape, ToolResult

_WORD = re.compile(r"[a-z]+")


def _words(text: str) -> set[str]:
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text).lower()
    out = set()
    for w in _WORD.findall(text):
        out.add(w)
        if w.endswith("s") and len(w) > 3:
            out.add(w[:-1])
    return out


class SpecShapeA(Shape):
    key = "A"
    title = "One tool per endpoint"

    def __init__(self, api_url: str, ops: Sequence[SpecOp], label: str):
        super().__init__(api_url)
        self.client = SpecClient(api_url, ops)
        self._tools: list[dict[str, Any]] = [{"name": op.name, "description": op.summary or op.name, "inputSchema": input_schema(op)}
                                            for op in ops]

    def tools(self) -> list[dict[str, Any]]:
        return self._tools

    def dispatch(self, name: str, args: dict[str, Any]) -> object:
        return self.client.call(name, args)


class SpecShapeC(Shape):
    key = "C"
    title = "search_api plus run_code"

    def __init__(self, api_url: str, ops: Sequence[SpecOp], label: str, var: str, sandbox_api: str,
                 timeout: float = DEFAULT_TIMEOUT):
        super().__init__(api_url)
        self.ops: Sequence[SpecOp] = ops
        self.var = var
        self.sandbox_api = sandbox_api
        self.timeout = timeout
        self._tools: list[dict[str, Any]] = [
            {"name": "search_api", "description": (
                f"Search the {label} API. Returns matching client methods with their Python signatures and notes. "
                'Use query "*" to list every method name.'),
             "inputSchema": {"type": "object", "properties": {
                 "query": {"type": "string", "description": "Words to look for, for example \"order pet\"."},
                 "limit": {"type": "integer", "description": "Most results to return. Default 5."},
             }, "required": ["query"], "additionalProperties": False}},
            {"name": "run_code", "description": (
                f"Run a short Python script. The global `{var}` is a {label} client: call methods with keyword arguments, "
                f"for example {var}.{ops[0].name}(...). Each method returns the decoded JSON reply. Errors raise ApiCallError. "
                f"Allowed imports: {', '.join(ALLOWED_IMPORTS)}. Names that start with _ are blocked. "
                f"print() what you need back. Output is cut at 20,000 characters. Time limit {DEFAULT_TIMEOUT:g} seconds."),
             "inputSchema": {"type": "object", "properties": {"code": {"type": "string", "description": "Python source."}},
                             "required": ["code"], "additionalProperties": False}},
        ]

    def tools(self) -> list[dict[str, Any]]:
        return self._tools

    def describe(self, op: SpecOp) -> dict[str, Any]:
        return {"method": op.name, "signature": signature(op, self.var), "summary": op.summary,
                "params": {p.name: p.description or str(p.schema.get("type", "")) for p in op.params}}

    def search(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        if query.strip() == "*":
            return [{"method": op.name, "summary": op.summary} for op in self.ops]
        q = _words(query)
        scored: list[tuple[int, int, SpecOp]] = []
        for i, op in enumerate(self.ops):
            name_words = _words(op.name)
            text_words = _words(op.summary + " " + op.path + " " + " ".join(p.name + " " + p.description for p in op.params))
            score = 3 * len(q & name_words) + len(q & text_words)
            if score:
                scored.append((-score, i, op))
        return [self.describe(op) for _, _, op in sorted(scored)[: max(1, int(limit))]]

    def dispatch(self, name: str, args: dict[str, Any]) -> object:
        if name == "search_api":
            if set(args) - {"query", "limit"} or "query" not in args:
                raise ValueError("search_api takes query and optional limit")
            hits = self.search(str(args["query"]), args.get("limit") or 5)
            return {"results": hits} if hits else {"results": [], "hint": 'No match. Try query "*" for the full list.'}
        if set(args) - {"code"} or not isinstance(args.get("code"), str):
            raise ValueError("run_code takes one string argument: code")
        result = run_code(args["code"], self.api_url, timeout=self.timeout, api=self.sandbox_api)
        return ToolResult(result.as_text(), is_error=result.error is not None)
