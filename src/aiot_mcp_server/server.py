"""Stdio-to-Streamable-HTTP MCP bridge for aiot.do industrial CNC & PLC knowledge.

All 11 read-only tools are registered locally with full schemas and docstrings so
any MCP client or directory scanner (Glama, Smithery, MCP Inspector) can execute
``initialize`` and ``tools/list`` offline without requiring an API key.

When a tool is invoked, requests are forwarded over HTTPS using MCP Streamable HTTP
to ``AIOT_MCP_ENDPOINT`` (default: ``https://aiot.do/mcp-search/``) authenticated
with ``Authorization: Bearer <AIOT_MCP_API_KEY>``.
"""

from __future__ import annotations

import asyncio
import inspect
import json
import os
from typing import Any

import httpx

from aiot_mcp_server import __version__

try:
    from mcp.server.fastmcp import FastMCP as _McpServerClass
except ModuleNotFoundError:
    from mcp.server.mcpserver import MCPServer as _McpServerClass

DEFAULT_ENDPOINT = "https://aiot.do/mcp-search/"
DEFAULT_TIMEOUT_SECONDS = 30.0
PROTOCOL_VERSION = "2025-06-18"
GUIDE_URL = "https://aiot.do/en/docs/mcp-guide"
ACCOUNT_URL = "https://aiot.do/en/account"

_MISSING_KEY_MESSAGE = (
    "AIOT_MCP_API_KEY is not set.\n\n"
    "To call aiot.do MCP tools, generate a free API key (1,000 calls/month, no "
    f"subscription required) at {ACCOUNT_URL} and set AIOT_MCP_API_KEY in your "
    "MCP client environment (format: mcp_xxxxxxxx).\n\n"
    f"Full setup guide (including direct Streamable HTTP at {DEFAULT_ENDPOINT}): "
    f"{GUIDE_URL}"
)


def _create_server() -> Any:
    """Instantiate the official MCP server across both mcp 1.x (FastMCP) and 2.x (MCPServer)."""
    init_params = inspect.signature(_McpServerClass.__init__).parameters
    kwargs: dict[str, Any] = {"name": "aiot-search"}
    instructions = (
        "Read-only industrial CNC & PLC knowledge and source-code search for aiot.do. "
        "Covers 20+ CNC controls (FANUC FOCAS, Haas, Okuma, Mazak, Siemens 840D, "
        "HEIDENHAIN, Mitsubishi MELDAS, Syntec) and 26 PLC brands (Siemens S7, "
        "Allen-Bradley CIP, Mitsubishi MELSEC/FX5U, Omron FINS, Beckhoff ADS, "
        "Modbus TCP/RTU, OPC UA, SECS/GEM)."
    )
    if "instructions" in init_params:
        kwargs["instructions"] = instructions
    if "website_url" in init_params:
        kwargs["website_url"] = GUIDE_URL
    return _McpServerClass(**kwargs)


mcp = _create_server()


def _readonly_tool_kwargs() -> dict[str, Any]:
    """Attach read-only ToolAnnotations when supported by the installed mcp SDK."""
    try:
        try:
            from mcp.types import ToolAnnotations
        except ModuleNotFoundError:
            from mcp_types import ToolAnnotations

        sig = inspect.signature(mcp.tool)
        if "annotations" in sig.parameters:
            return {
                "annotations": ToolAnnotations(
                    readOnlyHint=True,
                    destructiveHint=False,
                    idempotentHint=True,
                    openWorldHint=True,
                )
            }
    except Exception:
        pass
    return {}


_TOOL_KWARGS = _readonly_tool_kwargs()


def _register_tool(fn):
    """Register a read-only MCP tool with dedented docstring and annotations."""
    kwargs = dict(_TOOL_KWARGS)
    if fn.__doc__:
        kwargs["description"] = inspect.cleandoc(fn.__doc__)
    return mcp.tool(**kwargs)(fn)


def _get_endpoint() -> str:
    raw = os.environ.get("AIOT_MCP_ENDPOINT", "").strip()
    if not raw:
        return DEFAULT_ENDPOINT
    if not raw.startswith(("https://", "http://")):
        raise ValueError(
            f"AIOT_MCP_ENDPOINT must start with https:// or http:// (got: {raw!r})"
        )
    return raw


def _get_api_key() -> str:
    raw = os.environ.get("AIOT_MCP_API_KEY", "").strip()
    if raw.lower().startswith("bearer "):
        raw = raw[7:].strip()
    return raw


def _get_timeout() -> float:
    raw = os.environ.get("AIOT_MCP_TIMEOUT", "").strip()
    if raw:
        try:
            val = float(raw)
            if val > 0:
                return val
        except ValueError:
            pass
    return DEFAULT_TIMEOUT_SECONDS


def parse_mcp_http_payload(
    body: str, content_type: str = "", expected_id: int | str | None = None
) -> dict[str, Any]:
    """Parse an MCP Streamable HTTP response (either JSON or text/event-stream SSE).

    Returns the matching JSON-RPC message dict. Raises ValueError if no valid
    JSON-RPC object can be extracted.
    """
    text = body.strip()
    if not text:
        raise ValueError("Empty response body from upstream MCP server.")

    ct = (content_type or "").lower()
    is_sse = "text/event-stream" in ct or text.startswith(("event:", "data:", ":"))

    if not is_sse:
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            raise ValueError("Expected a JSON-RPC object from upstream MCP server.")
        return parsed

    messages: list[dict[str, Any]] = []
    data_lines: list[str] = []

    def _flush() -> None:
        if not data_lines:
            return
        payload = "\n".join(data_lines).strip()
        data_lines.clear()
        if not payload or payload == "[DONE]":
            return
        try:
            obj = json.loads(payload)
        except json.JSONDecodeError:
            return
        if isinstance(obj, dict):
            messages.append(obj)

    for line in body.splitlines():
        stripped = line.rstrip("\r")
        if stripped == "":
            _flush()
        elif stripped.startswith("data:"):
            data_lines.append(stripped[5:].lstrip(" "))
    _flush()

    if not messages:
        raise ValueError("No JSON-RPC payload found in SSE response stream.")

    if expected_id is not None:
        for msg in reversed(messages):
            if msg.get("id") == expected_id and ("result" in msg or "error" in msg):
                return msg

    for msg in reversed(messages):
        if "result" in msg or "error" in msg:
            return msg

    return messages[-1]


def extract_tool_result_text(rpc_payload: dict[str, Any]) -> str:
    """Convert a JSON-RPC tools/call response payload into plain text."""
    if "error" in rpc_payload and rpc_payload["error"] is not None:
        err = rpc_payload["error"]
        if isinstance(err, dict):
            code = err.get("code", "unknown")
            msg = err.get("message", str(err))
            return f"ERROR: upstream MCP error ({code}): {msg}"
        return f"ERROR: upstream MCP error: {err}"

    result = rpc_payload.get("result")
    if isinstance(result, str):
        return result
    if not isinstance(result, dict):
        return json.dumps(result, ensure_ascii=False)

    content = result.get("content")
    if isinstance(content, list):
        text_parts: list[str] = []
        for item in content:
            if isinstance(item, dict):
                if item.get("type") == "text" and isinstance(item.get("text"), str):
                    text_parts.append(item["text"])
                elif "text" in item and isinstance(item["text"], str):
                    text_parts.append(item["text"])
        if text_parts:
            return "\n".join(text_parts)

    if "structuredContent" in result and result["structuredContent"] is not None:
        return json.dumps(result["structuredContent"], ensure_ascii=False)

    return json.dumps(result, ensure_ascii=False)


def _format_http_error(response: httpx.Response) -> str:
    """Format an upstream HTTP error cleanly without leaking credentials."""
    detail = ""
    try:
        data = response.json()
        if isinstance(data, dict):
            detail = str(data.get("message") or data.get("error") or "").strip()
    except Exception:
        detail = response.text.strip()[:240]

    if response.status_code == 401:
        return (
            "ERROR: Authentication failed (HTTP 401). Check that AIOT_MCP_API_KEY is "
            f"a valid, non-revoked key from {ACCOUNT_URL} (format: mcp_xxxxxxxx)."
            + (f" Upstream message: {detail}" if detail else "")
        )
    if response.status_code == 429:
        return (
            "ERROR: Rate limit or monthly MCP quota exceeded (HTTP 429)."
            + (f" {detail}" if detail else f" Check quota at {ACCOUNT_URL}.")
        )
    return (
        f"ERROR: Upstream aiot.do MCP server returned HTTP {response.status_code}."
        + (f" {detail}" if detail else "")
    )


class RemoteMcpBridge:
    """Async MCP Streamable HTTP client with lazy session caching and retry-on-expiry."""

    def __init__(self, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._transport = transport
        self._lock = asyncio.Lock()
        self._session_id: str = ""
        self._session_endpoint: str = ""
        self._session_key: str = ""
        self._req_id: int = 1

    def _next_id(self) -> int:
        self._req_id += 1
        return self._req_id

    def _base_headers(self, api_key: str, session_id: str = "") -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
            "User-Agent": f"aiot-mcp-server/{__version__}",
        }
        if session_id:
            headers["Mcp-Session-Id"] = session_id
        return headers

    def _reset_session(self) -> None:
        self._session_id = ""
        self._session_endpoint = ""
        self._session_key = ""

    async def _initialize(
        self, client: httpx.AsyncClient, endpoint: str, api_key: str
    ) -> tuple[str | None, str | None]:
        """Run MCP initialize + notifications/initialized.

        Returns ``(session_id, error_message)``. ``session_id`` may be ``""`` if
        the server operates statelessly.
        """
        init_id = self._next_id()
        init_payload = {
            "jsonrpc": "2.0",
            "id": init_id,
            "method": "initialize",
            "params": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "aiot-mcp-server", "version": __version__},
            },
        }
        resp = await client.post(
            endpoint,
            json=init_payload,
            headers=self._base_headers(api_key),
        )
        if resp.status_code != 200:
            return None, _format_http_error(resp)

        # Validate initialize JSON-RPC response (JSON or SSE).
        try:
            rpc = parse_mcp_http_payload(
                resp.text, resp.headers.get("content-type", ""), expected_id=init_id
            )
        except Exception as exc:
            return None, f"ERROR: Failed to parse MCP initialize response: {exc}"
        if "error" in rpc and rpc["error"] is not None:
            return None, extract_tool_result_text(rpc)

        session_id = resp.headers.get("mcp-session-id", "").strip()
        if session_id:
            notif_payload = {
                "jsonrpc": "2.0",
                "method": "notifications/initialized",
            }
            notif_resp = await client.post(
                endpoint,
                json=notif_payload,
                headers=self._base_headers(api_key, session_id=session_id),
            )
            if notif_resp.status_code not in (200, 202, 204):
                return None, _format_http_error(notif_resp)

        self._session_id = session_id
        self._session_endpoint = endpoint
        self._session_key = api_key
        return session_id, None

    async def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> str:
        """Forward a tools/call invocation to the upstream aiot.do MCP server."""
        api_key = _get_api_key()
        if not api_key:
            return _MISSING_KEY_MESSAGE

        try:
            endpoint = _get_endpoint()
        except ValueError as exc:
            return f"ERROR: {exc}"

        timeout = _get_timeout()
        async with self._lock:
            try:
                async with httpx.AsyncClient(
                    timeout=timeout,
                    follow_redirects=True,
                    transport=self._transport,
                ) as client:
                    if (
                        self._session_endpoint != endpoint
                        or self._session_key != api_key
                    ):
                        self._reset_session()

                    if not self._session_endpoint:
                        _, err = await self._initialize(client, endpoint, api_key)
                        if err is not None:
                            return err

                    for attempt in range(2):
                        call_id = self._next_id()
                        call_payload = {
                            "jsonrpc": "2.0",
                            "id": call_id,
                            "method": "tools/call",
                            "params": {
                                "name": tool_name,
                                "arguments": arguments,
                            },
                        }
                        resp = await client.post(
                            endpoint,
                            json=call_payload,
                            headers=self._base_headers(
                                api_key, session_id=self._session_id
                            ),
                        )
                        if (
                            attempt == 0
                            and self._session_id
                            and resp.status_code in (400, 404)
                        ):
                            # Session likely expired on upstream restart; re-initialize once.
                            self._reset_session()
                            _, err = await self._initialize(client, endpoint, api_key)
                            if err is not None:
                                return err
                            continue

                        if resp.status_code != 200:
                            return _format_http_error(resp)

                        try:
                            rpc = parse_mcp_http_payload(
                                resp.text,
                                resp.headers.get("content-type", ""),
                                expected_id=call_id,
                            )
                        except Exception as exc:
                            return (
                                f"ERROR: Failed to parse MCP tools/call response: {exc}"
                            )
                        return extract_tool_result_text(rpc)
            except httpx.TimeoutException:
                return (
                    f"ERROR: Timed out after {timeout:g}s waiting for {endpoint}. "
                    "Retry or increase AIOT_MCP_TIMEOUT."
                )
            except httpx.HTTPError as exc:
                return f"ERROR: Network error contacting {endpoint}: {exc}"

        return "ERROR: Upstream MCP request did not complete."


_bridge = RemoteMcpBridge()


# ---------------------------------------------------------------------------
# Registered MCP Tools (11 read-only tools matching aiot.do /mcp-search/)
# ---------------------------------------------------------------------------


@_register_tool
async def search_knowledge(query: str) -> str:
    """Search the aiot.do industrial CNC & PLC knowledge base.

    Searches public titles, summaries, and topic tags across guides, resources,
    source-code projects, and manuals. Full-text body search covers all free
    public content plus guides, series, bundles, projects, and manuals owned by
    the caller's account. Unowned paid hits return title/summary metadata with
    a purchase link.

    Args:
        query: Search keywords (e.g. "FANUC FOCAS Ethernet", "FX5U Modbus TCP",
            "Siemens S7 DB read", "Syntec error -18").
    """
    return await _bridge.call_tool("search_knowledge", {"query": query})


@_register_tool
async def get_document(slug: str) -> str:
    """Retrieve the full Markdown content of a published aiot.do guide.

    Returns the title, summary, hardware verification metadata (when present),
    and complete Markdown body for free public guides or guides owned by the
    caller (via single purchase, series, or bundle). For unowned paid guides,
    returns a purchase notice — use ``get_document_preview`` to inspect the
    free preview first.

    Args:
        slug: Document slug returned by ``search_knowledge`` or
            ``list_series_columns`` (e.g. "fanuc-cnc-overview").
    """
    return await _bridge.call_tool("get_document", {"slug": slug})


@_register_tool
async def get_document_preview(slug: str) -> str:
    """Retrieve the public pre-paywall preview of a published aiot.do guide.

    Returns the title, summary, and public preview section visible before the
    paywall so you can evaluate whether a paid guide matches your hardware or
    protocol problem before purchasing.

    Args:
        slug: Document slug returned by ``search_knowledge``.
    """
    return await _bridge.call_tool("get_document_preview", {"slug": slug})


@_register_tool
async def list_categories() -> str:
    """List all industrial controller, PLC, and protocol categories on aiot.do.

    Returns each category's ``slug`` and display name, which can be passed to
    ``list_series_columns(category_slug=...)`` to browse structured series.
    """
    return await _bridge.call_tool("list_categories", {})


@_register_tool
async def list_topics() -> str:
    """List all public topic tags on aiot.do with published document counts.

    Only counts published, non-private documents (draft and internal-only tags
    are excluded).
    """
    return await _bridge.call_tool("list_topics", {})


@_register_tool
async def list_series_columns(category_slug: str = "") -> str:
    """List public multi-part engineering series columns on aiot.do.

    Returns each series slug, title, category slug, document count, estimated
    reading time in minutes, and first-article slug.

    Args:
        category_slug: Optional category slug from ``list_categories`` to
            filter results. Leave empty to list all public series.
    """
    return await _bridge.call_tool(
        "list_series_columns", {"category_slug": category_slug}
    )


@_register_tool
async def search_projects(query: str) -> str:
    """Search industrial C#, C++, and Node-RED source-code packages on aiot.do.

    Matches public project titles and summaries across the catalog, and searches
    file paths and code bodies inside free public projects plus projects owned
    by the caller's account.

    Args:
        query: Search keywords (e.g. "fanuc focas", "modbus tcp", "syntec",
            "siemens s7").
    """
    return await _bridge.call_tool("search_projects", {"query": query})


@_register_tool
async def get_project_file(
    slug: str,
    path: str,
    symbol: str = "",
    offset: int = 0,
    limit: int = 0,
) -> str:
    """Read a source file from a free or caller-owned aiot.do project.

    Supports three granularities: whole file, exact symbol definition span
    (via ``symbol``), or a bounded 1-indexed line window (``offset`` / ``limit``,
    capped at 400 lines per call). Unowned paid projects return a purchase hint.

    Args:
        slug: Project slug returned by ``search_projects``.
        path: Relative file path inside the project (e.g. "README.md" or
            "src/Client.cs").
        symbol: Optional function, class, or method name to extract only its
            definition span.
        offset: Optional 1-indexed starting line number for windowed reading
            (0 reads from the start).
        limit: Optional maximum number of lines to return (0 returns whole file
            when ``offset`` is 0, or 200 lines when ``offset`` is set; max 400).
    """
    return await _bridge.call_tool(
        "get_project_file",
        {
            "slug": slug,
            "path": path,
            "symbol": symbol,
            "offset": offset,
            "limit": limit,
        },
    )


@_register_tool
async def get_repo_map(slug: str) -> str:
    """Retrieve the code map (symbols and signatures) of a free or owned project.

    Provides a compact structural outline of classes, functions, structs, and
    line numbers generated via tree-sitter so you can locate files and symbols
    before calling ``get_project_file``.

    Args:
        slug: Project slug returned by ``search_projects``.
    """
    return await _bridge.call_tool("get_repo_map", {"slug": slug})


@_register_tool
async def get_callers(slug: str, symbol: str) -> str:
    """Find symbol definitions (DEF) and cross-file caller references (REF) in a project.

    Useful for impact analysis and tracing protocol/driver call chains inside
    free or caller-owned source-code packages on aiot.do.

    Args:
        slug: Project slug returned by ``search_projects``.
        symbol: Symbol name (function, method, or class) to inspect.
    """
    return await _bridge.call_tool("get_callers", {"slug": slug, "symbol": symbol})


@_register_tool
async def get_project_wiki(slug: str) -> str:
    """Retrieve the Markdown architecture overview wiki for a free or owned project.

    Returns a structured architectural walkthrough covering entry points,
    protocol layers, and key modules of the industrial engineering package.

    Args:
        slug: Project slug returned by ``search_projects``.
    """
    return await _bridge.call_tool("get_project_wiki", {"slug": slug})


def main() -> None:
    """Entry point for the ``aiot-mcp-server`` stdio MCP server."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
