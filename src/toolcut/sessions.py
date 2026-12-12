"""Tool sessions: how a harness or agent talks to a shape. In process, or over real MCP stdio.

Every session logs each call (name, argument bytes, result bytes, seconds, error flag) so the
metrics come from what actually crossed the boundary.
"""

from __future__ import annotations

import json
import sys
import time
from dataclasses import dataclass, field
from typing import Any

from .shapes import Shape, ToolResult


@dataclass
class CallLog:
    name: str
    arg_bytes: int
    result_bytes: int
    seconds: float
    is_error: bool


@dataclass
class Session:
    log: list[CallLog] = field(default_factory=list)

    def list_tools(self) -> list[dict[str, Any]]:
        raise NotImplementedError

    def _call(self, name: str, args: dict[str, Any]) -> ToolResult:
        raise NotImplementedError

    def call(self, name: str, args: dict[str, Any]) -> ToolResult:
        start = time.perf_counter()
        result = self._call(name, args)
        self.log.append(CallLog(name, len(json.dumps(args, separators=(",", ":"), ensure_ascii=False).encode()), len(result.text.encode()),
                                time.perf_counter() - start, result.is_error))
        return result

    def close(self) -> None:
        pass

    def __enter__(self) -> Session:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class InProcessSession(Session):
    def __init__(self, shape_key: str, api_url: str, api: str = "taskdesk"):
        from .apis import make_shape

        super().__init__()
        self.shape: Shape = make_shape(shape_key, api_url, api)

    def list_tools(self) -> list[dict[str, Any]]:
        return self.shape.list_tools()

    def _call(self, name: str, args: dict[str, Any]) -> ToolResult:
        return self.shape.call_tool(name, args)


class McpSession(Session):
    """Starts `python -m toolcut.mcp_server` as a child and talks MCP over stdio."""

    def __init__(self, shape_key: str, api_url: str, timeout: float = 60.0, api: str = "taskdesk"):
        super().__init__()
        from anyio.from_thread import start_blocking_portal
        from mcp import Client, StdioServerParameters

        self._portal_cm = start_blocking_portal()
        self._portal: Any = self._portal_cm.__enter__()
        self._client: Any = None
        self._client_cm: Any = None
        extra: list[str] = [] if api == "taskdesk" else ["--api", api]
        params = StdioServerParameters(command=sys.executable, args=["-m", "toolcut.mcp_server", "--shape", shape_key, "--api-url", api_url, *extra])
        try:
            self._client_cm = self._portal.wrap_async_context_manager(Client(params, read_timeout_seconds=timeout))
            self._client = self._client_cm.__enter__()
        except BaseException:
            self._portal_cm.__exit__(None, None, None)
            raise

    def list_tools(self) -> list[dict[str, Any]]:
        result = self._portal.call(self._client.list_tools)
        out: list[dict[str, Any]] = []
        for tool in result.tools:
            out.append(dict(tool.model_dump(by_alias=True, exclude_none=True)))
        return out

    def _call(self, name: str, args: dict[str, Any]) -> ToolResult:
        result = self._portal.call(self._client.call_tool, name, args)
        text = "".join(c.text for c in result.content if getattr(c, "type", "") == "text")
        return ToolResult(text, bool(result.is_error))

    def close(self) -> None:
        try:
            self._client_cm.__exit__(None, None, None)
        finally:
            self._portal_cm.__exit__(None, None, None)


def open_session(shape_key: str, api_url: str, transport: str = "inprocess", api: str = "taskdesk") -> Session:
    if transport == "mcp":
        return McpSession(shape_key, api_url, api=api)
    if transport == "inprocess":
        return InProcessSession(shape_key, api_url, api)
    raise ValueError(f"unknown transport {transport}")
