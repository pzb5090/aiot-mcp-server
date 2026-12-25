"""Tests for aiot-mcp-server offline schema registration and HTTP bridge."""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path

import httpx
import pytest

from aiot_mcp_server.server import (
    GUIDE_URL,
    RemoteMcpBridge,
    extract_tool_result_text,
    parse_mcp_http_payload,
)

EXPECTED_TOOLS: dict[str, tuple[set[str], set[str]]] = {
    "search_knowledge": ({"query"}, {"query"}),
    "get_document": ({"slug"}, {"slug"}),
    "get_document_preview": ({"slug"}, {"slug"}),
    "list_categories": (set(), set()),
    "list_topics": (set(), set()),
    "list_series_columns": ({"category_slug"}, set()),
    "search_projects": ({"query"}, {"query"}),
    "get_project_file": ({"slug", "path", "symbol", "offset", "limit"}, {"slug", "path"}),
    "get_repo_map": ({"slug"}, {"slug"}),
    "get_callers": ({"slug", "symbol"}, {"slug", "symbol"}),
    "get_project_wiki": ({"slug"}, {"slug"}),
}


def _stdio_rpc(messages: list[dict]) -> list[dict]:
    """Run aiot_mcp_server.server over stdio with no AIOT_MCP_API_KEY and collect replies."""
    env = {k: v for k, v in os.environ.items() if k != "AIOT_MCP_API_KEY"}
    src_dir = str(Path(__file__).resolve().parents[1] / "src")
    env["PYTHONPATH"] = src_dir + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
    )
    expected_ids = {m["id"] for m in messages if "id" in m}
    proc = subprocess.Popen(
        [sys.executable, "-m", "aiot_mcp_server.server"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )
    assert proc.stdin is not None and proc.stdout is not None and proc.stderr is not None
    replies: list[dict] = []
    seen_ids: set[int] = set()
    try:
        for msg in messages:
            proc.stdin.write(json.dumps(msg) + "\n")
            proc.stdin.flush()
            if "id" in msg:
                while msg["id"] not in seen_ids:
                    line = proc.stdout.readline()
                    if not line:
                        break
                    line = line.strip()
                    if not line:
                        continue
                    obj = json.loads(line)
                    replies.append(obj)
                    if "id" in obj:
                        seen_ids.add(obj["id"])
        proc.stdin.close()
        stderr = proc.stderr.read()
        proc.wait(timeout=15)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
    assert proc.returncode == 0, f"server exited {proc.returncode}: {stderr}"
    assert seen_ids >= expected_ids, f"missing replies: {expected_ids - seen_ids}; stderr={stderr}"
    return replies


def test_stdio_offline_initialize_tools_list_and_no_key_call():
    """initialize + tools/list returns all 11 exact tools offline; tools/call returns setup guide."""
    replies = _stdio_rpc(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "pytest", "version": "1.0"},
                },
            },
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "search_knowledge", "arguments": {"query": "fanuc"}},
            },
        ]
    )
    by_id = {r["id"]: r for r in replies if "id" in r}
    assert 1 in by_id and "result" in by_id[1]
    assert 2 in by_id and "result" in by_id[2]

    tools = by_id[2]["result"]["tools"]
    assert len(tools) == 11
    tool_map = {t["name"]: t for t in tools}
    assert set(tool_map.keys()) == set(EXPECTED_TOOLS.keys())

    for name, (expected_props, expected_required) in EXPECTED_TOOLS.items():
        schema = tool_map[name]["inputSchema"]
        props = set(schema.get("properties", {}).keys())
        required = set(schema.get("required", []))
        assert props == expected_props, f"{name}: props {props} != {expected_props}"
        assert required == expected_required, (
            f"{name}: required {required} != {expected_required}"
        )
        assert tool_map[name].get("description"), f"{name}: missing description"

    # Verify get_project_file integer types and defaults.
    gpf_props = tool_map["get_project_file"]["inputSchema"]["properties"]
    assert gpf_props["offset"]["type"] == "integer"
    assert gpf_props["limit"]["type"] == "integer"
    assert gpf_props["symbol"]["type"] == "string"

    # No-key tools/call returns helpful English setup message.
    assert 3 in by_id and "result" in by_id[3]
    text = extract_tool_result_text(by_id[3])
    assert "AIOT_MCP_API_KEY" in text
    assert GUIDE_URL in text
    assert "1,000" in text


def test_parse_mcp_http_payload_json_and_sse():
    """Supports plain JSON, single SSE event, and multi-event SSE streams."""
    json_body = json.dumps({"jsonrpc": "2.0", "id": 5, "result": {"content": [{"type": "text", "text": "ok"}]}})
    assert parse_mcp_http_payload(json_body, "application/json", expected_id=5)["id"] == 5

    sse_body = (
        "event: message\n"
        'data: {"jsonrpc":"2.0","method":"notifications/progress","params":{"progress":1}}\n'
        "\n"
        "event: message\n"
        'data: {"jsonrpc":"2.0","id":7,\n'
        'data: "result":{"content":[{"type":"text","text":"fanuc-cnc-overview"}]}}\n'
        "\n"
    )
    parsed = parse_mcp_http_payload(sse_body, "text/event-stream", expected_id=7)
    assert parsed["id"] == 7
    assert extract_tool_result_text(parsed) == "fanuc-cnc-overview"


def test_remote_bridge_sse_session_and_retry(monkeypatch):
    """Bridge authenticates, caches session ID, parses SSE, and retries once on expired session."""
    monkeypatch.setenv("AIOT_MCP_API_KEY", "Bearer mcp_test_dummy_key")
    monkeypatch.setenv("AIOT_MCP_ENDPOINT", "https://aiot.do/mcp-search/")

    calls: list[tuple[str, str]] = []
    expired_once = {"done": False}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == "Bearer mcp_test_dummy_key"
        assert "text/event-stream" in request.headers["accept"]
        assert "application/json" in request.headers["accept"]
        body = json.loads(request.content.decode())
        method = body["method"]
        sid = request.headers.get("mcp-session-id", "")
        calls.append((method, sid))

        if method == "initialize":
            new_sid = "sess-2" if expired_once["done"] else "sess-1"
            sse = (
                "event: message\n"
                f'data: {json.dumps({"jsonrpc": "2.0", "id": body["id"], "result": {"protocolVersion": "2025-06-18"}})}\n\n'
            )
            return httpx.Response(
                200,
                text=sse,
                headers={"content-type": "text/event-stream", "mcp-session-id": new_sid},
            )
        if method == "notifications/initialized":
            return httpx.Response(202)
        if method == "tools/call":
            if sid == "sess-1" and body["params"]["arguments"].get("query") == "expire":
                expired_once["done"] = True
                return httpx.Response(404, json={"error": "session expired"})
            sse = (
                "event: message\n"
                f'data: {json.dumps({"jsonrpc": "2.0", "id": body["id"], "result": {"content": [{"type": "text", "text": f"hit:{sid}"}]}})}\n\n'
            )
            return httpx.Response(200, text=sse, headers={"content-type": "text/event-stream"})
        raise AssertionError(f"Unexpected method: {method}")

    bridge = RemoteMcpBridge(transport=httpx.MockTransport(handler))

    async def _run():
        r1 = await bridge.call_tool("search_knowledge", {"query": "fanuc"})
        r2 = await bridge.call_tool("search_knowledge", {"query": "modbus"})
        r3 = await bridge.call_tool("search_knowledge", {"query": "expire"})
        return r1, r2, r3

    r1, r2, r3 = asyncio.run(_run())
    assert r1 == "hit:sess-1"
    assert r2 == "hit:sess-1"
    assert r3 == "hit:sess-2"
    # Second call reused sess-1 without re-initializing; third re-initialized once after 404.
    assert [m for m, _ in calls] == [
        "initialize",
        "notifications/initialized",
        "tools/call",
        "tools/call",
        "tools/call",
        "initialize",
        "notifications/initialized",
        "tools/call",
    ]
