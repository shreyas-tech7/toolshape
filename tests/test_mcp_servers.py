"""Each shape runs as a real MCP server over stdio with the official SDK."""

import json

import pytest

from toolcut.sessions import InProcessSession, McpSession


@pytest.mark.parametrize("shape_key", ["A", "B", "C", "D"])
def test_mcp_tool_list_matches_in_process(api, shape_key):
    with McpSession(shape_key, api.url) as m:
        mcp_tools = m.list_tools()
    local = InProcessSession(shape_key, api.url).list_tools()
    assert json.dumps(mcp_tools, sort_keys=True) == json.dumps(local, sort_keys=True)


def test_mcp_calls_and_errors(api):
    with McpSession("A", api.url) as m:
        ok = m.call("get_task", {"task_id": 2})
        bad = m.call("get_task", {"task_id": 999})
    assert not ok.is_error and json.loads(ok.text)["id"] == 2
    assert bad.is_error and "not found" in bad.text
    with McpSession("C", api.url) as m:
        r = m.call("run_code", {"code": "print(taskdesk.get_user(user_id=3)['name'])"})
    assert r.text.strip() == "Aiko Tanaka"


def test_mcp_server_refuses_a_non_local_api():
    from toolcut.mcp_server import main

    with pytest.raises(SystemExit):
        main(["--shape", "A", "--api-url", "http://10.0.0.1:80"])


def test_server_accepts_only_local_api_urls():
    from toolcut.mcp_server import is_local_url

    assert is_local_url("http://127.0.0.1:8000")
    assert is_local_url("http://localhost:9/x")
    for bad in ("http://localhost:@evil.test/", "http://127.0.0.1.evil.test:80", "https://127.0.0.1:80",
                "http://10.0.0.1:80", "http://127.0.0.1", "http://user@127.0.0.1:80"):
        assert not is_local_url(bad), bad


@pytest.mark.parametrize("shape_key", ["A", "B", "C", "D"])
def test_mcp_tool_list_bytes_match_the_results_file_and_the_readme(api, shape_key):
    """The bytes the README quotes are the bytes a real MCP client reads from the server."""
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    with McpSession(shape_key, api.url) as m:
        tools = [{"name": t["name"], "description": t.get("description", ""), "inputSchema": t["inputSchema"]} for t in m.list_tools()]
    n = len(json.dumps(tools, separators=(",", ":"), sort_keys=True).encode())
    recorded = json.loads((root / "results" / "tool_sizes.json").read_text())["shapes"][shape_key]
    assert n == recorded["bytes"] and len(tools) == recorded["tools"]
    assert f"{n:,}" in (root / "README.md").read_text()
