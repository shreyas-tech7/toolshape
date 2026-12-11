"""What every shape provides. A shape is a list of tools plus a way to call them."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from ..openapi import ApiCallError
from ..taskdesk.client import TaskDeskError

_SUGGESTION = re.compile(r"\. Did you mean '[^']*'\?$")


def _plain(text: str) -> str:
    """Drop the spelling hint that Python 3.13 adds to some TypeError text, so replay matches on any version."""
    return _SUGGESTION.sub("", text)


@dataclass
class ToolResult:
    text: str
    is_error: bool = False


class Shape:
    """Base class. Subclasses set key, title and implement tools() and dispatch()."""

    key = "?"
    title = "?"

    def __init__(self, api_url: str) -> None:
        self.api_url = api_url

    def tools(self) -> list[dict[str, Any]]:
        """MCP tool definitions: dicts with name, description and inputSchema."""
        raise NotImplementedError

    def dispatch(self, name: str, args: dict[str, Any]) -> object:
        raise NotImplementedError

    def list_tools(self) -> list[dict[str, Any]]:
        return self.tools()

    def call_tool(self, name: str, args: dict[str, Any] | None) -> ToolResult:
        """Run one tool call. Errors come back as text with is_error set, never as exceptions."""
        args = args or {}
        if name not in {t["name"] for t in self.tools()}:
            return ToolResult(json.dumps({"error": f"unknown tool {name}"}), True)
        if not isinstance(args, dict):
            return ToolResult(json.dumps({"error": "arguments must be a JSON object"}), True)
        try:
            out = self.dispatch(name, args)
        except (TaskDeskError, ApiCallError) as e:
            return ToolResult(json.dumps({"error": e.message, "status": e.status}), True)
        except (TypeError, ValueError, KeyError) as e:
            return ToolResult(json.dumps({"error": _plain(str(e))}), True)
        if isinstance(out, ToolResult):
            return out
        return ToolResult(json.dumps(out, separators=(",", ":")))
