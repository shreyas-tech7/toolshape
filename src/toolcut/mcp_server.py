"""Serve one shape as an MCP server over stdio with the official MCP Python SDK.

    python -m toolcut.mcp_server --shape A --api-url http://127.0.0.1:PORT
"""

from __future__ import annotations

import argparse
from typing import Any

import anyio
import mcp_types as types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

from .apis import API_NAMES, make_shape
from .shapes import SHAPES, Shape


def build_server(shape: Shape, name: str | None = None) -> Server:
    async def list_tools(ctx: Any, params: Any) -> Any:
        return types.ListToolsResult(tools=[types.Tool(**t) for t in shape.list_tools()])

    async def call_tool(ctx: Any, params: Any) -> Any:
        # Blocking HTTP and the sandbox run in a worker thread so the event loop stays free.
        result = await anyio.to_thread.run_sync(shape.call_tool, params.name, dict(params.arguments or {}))
        # The SDK model takes the camelCase alias, so mypy cannot see the field name.
        return types.CallToolResult(content=[types.TextContent(type="text", text=result.text)], isError=result.is_error)  # type: ignore[call-arg]

    return Server(name or f"toolcut-shape-{shape.key.lower()}", on_list_tools=list_tools, on_call_tool=call_tool)


def is_local_url(url: str) -> bool:
    """True only for http://127.0.0.1:PORT or http://localhost:PORT, with no user info."""
    from urllib.parse import urlsplit

    try:
        u = urlsplit(url)
        port = u.port
    except ValueError:
        return False
    return u.scheme == "http" and u.hostname in ("127.0.0.1", "localhost") and "@" not in u.netloc and port is not None


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--shape", required=True, choices=sorted(SHAPES))
    ap.add_argument("--api-url", required=True)
    ap.add_argument("--api", choices=API_NAMES, default="taskdesk", help="which fake API the shape fronts")
    args = ap.parse_args(argv)
    if not is_local_url(args.api_url):
        raise SystemExit("toolcut serves the local fake API only (http://127.0.0.1:PORT)")
    if args.api == "taskdesk":
        server = build_server(SHAPES[args.shape](args.api_url))
    else:
        try:
            shape = make_shape(args.shape, args.api_url, args.api)
        except ValueError as e:
            raise SystemExit(str(e)) from None
        server = build_server(shape, f"toolcut-{args.api}-shape-{args.shape.lower()}")

    async def run() -> Any:
        async with stdio_server() as (read, write):
            await server.run(read, write, server.create_initialization_options())

    anyio.run(run)


if __name__ == "__main__":
    main()
