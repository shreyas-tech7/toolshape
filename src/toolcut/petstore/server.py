"""HTTP mock of the Swagger Petstore (OpenAPI 3.0, version 1.0.27). Routes come from the vendored spec.
Binds to 127.0.0.1 only. The admin routes match TaskDesk's, so the harness scores both APIs the same way."""

from __future__ import annotations

import json
import re
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, unquote, urlsplit

from ..openapi import SpecOp
from . import OPS
from .db import ApiError, PetDB

MAX_BODY = 64 * 1024
ROUTES: list[tuple[SpecOp, re.Pattern[str]]] = [(op, re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", op.path) + "$"))
                                                for op in OPS]


def bind(op: SpecOp, path_args: dict[str, str], query: dict[str, list[str]], body: Any) -> dict[str, Any]:
    raw = [p for p in op.params if p.where == "body_raw"]
    if raw:
        if body is None:
            raise ApiError(400, "a JSON body is required")
        return {raw[0].name: body}
    body = body or {}
    if not isinstance(body, dict):
        raise ApiError(400, "body must be a JSON object")
    known = {p.name for p in op.params}
    extra = (set(body) | set(query)) - known
    if extra:
        raise ApiError(400, f"unknown parameter: {', '.join(sorted(extra))}")
    args = {}
    for p in op.params:
        src: Any = {"path": path_args, "query": query, "body": body}[p.where]
        if src.get(p.name) is None:
            if p.required:
                raise ApiError(400, f"missing required parameter {p.name}")
            continue
        v = src[p.name]
        if p.where == "query" and isinstance(v, list) and p.schema.get("type") != "array":
            v = v[-1]
        args[p.name] = v
    return args


class PetstoreServer:
    """Runs the Petstore mock on 127.0.0.1 in a background thread. Use as a context manager."""

    db: PetDB
    admin_token: str
    httpd: ThreadingHTTPServer
    host: str
    port: int
    url: str

    def __init__(self) -> None:
        self.db = PetDB()
        self.admin_token = secrets.token_hex(16)
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a: Any) -> None:
                pass

            def _send(self, status: int, payload: Any) -> None:
                data = json.dumps(payload).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def _handle(self, method: str) -> None:
                url = urlsplit(self.path)
                try:
                    length = int(self.headers.get("Content-Length") or 0)
                    if length > MAX_BODY:
                        raise ApiError(413, "body too large")
                    raw = self.rfile.read(length) if length else b""
                    if url.path.startswith("/_admin/"):
                        return self._admin(method, url.path)
                    for op, rx in ROUTES:
                        m = rx.match(url.path) if op.method == method else None
                        if m:
                            break
                    else:
                        raise ApiError(404, f"no route for {method} {url.path}")
                    try:
                        body = json.loads(raw) if raw else None
                    except json.JSONDecodeError:
                        raise ApiError(400, "body is not valid JSON") from None
                    query = dict(parse_qs(url.query).items())
                    assert m is not None
                    args = bind(op, {k: unquote(v) for k, v in m.groupdict().items()}, query, body)
                    self._send(200, server.db.call(op.name, args))
                except ApiError as e:
                    self._send(e.status, {"error": e.message})
                except TypeError as e:
                    self._send(400, {"error": str(e)})

            def _admin(self, method: str, path: str) -> None:
                if not secrets.compare_digest(self.headers.get("X-Admin-Token", ""), server.admin_token):
                    raise ApiError(403, "admin token required")
                if method == "GET" and path == "/_admin/dump":
                    d = server.db.dump()
                    return self._send(200, {"data": {t: list(rows.values()) for t, rows in d.items()}, "calls": list(server.db.calls)})
                raise ApiError(404, "no such admin route")

            def do_GET(self) -> None:
                self._handle("GET")

            def do_POST(self) -> None:
                self._handle("POST")

            def do_PUT(self) -> None:
                self._handle("PUT")

            def do_DELETE(self) -> None:
                self._handle("DELETE")

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.daemon_threads = True
        host = self.httpd.server_address[0]
        self.host = host if isinstance(host, str) else host.decode()
        self.port = self.httpd.server_address[1]
        self.url = f"http://{self.host}:{self.port}"
        self._thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def __enter__(self) -> PetstoreServer:
        self._thread.start()
        return self

    def __exit__(self, *exc: Any) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()

    def reset(self) -> None:
        self.db.reset()
