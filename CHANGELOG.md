# Changelog

All notable changes to `aiot-mcp-server` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-25

### Added

- **Stdio-to-Streamable-HTTP MCP bridge (`aiot-mcp-server`)** forwarding authenticated requests over HTTPS to `https://aiot.do/mcp-search/` (`AIOT_MCP_ENDPOINT` configurable) with `Authorization: Bearer <AIOT_MCP_API_KEY>`.
- **11 read-only MCP tools** registered locally with full schemas for offline `initialize` and `tools/list` inspection:
  - `search_knowledge` — Search guides, resources, projects, and manuals
  - `get_document` — Fetch full Markdown text for free or caller-owned guides
  - `get_document_preview` — Fetch public pre-paywall guide previews
  - `list_categories` — List CNC controller, PLC, and protocol categories
  - `list_topics` — List public topic tags with published document counts
  - `list_series_columns` — List public multi-part series columns
  - `search_projects` — Search C#, C++, and Node-RED source-code packages
  - `get_project_file` — Read project source files by full file, symbol span, or bounded line window
  - `get_repo_map` — Retrieve tree-sitter symbol & signature repository maps
  - `get_callers` — Find symbol definitions (`DEF`) and cross-file references (`REF`)
  - `get_project_wiki` — Fetch Markdown architecture overview wikis
- **Dual MCP SDK compatibility** supporting both `mcp 1.x` (`FastMCP`) and `mcp 2.x` (`MCPServer`), with read-only `ToolAnnotations` attached when supported.
- **Streamable HTTP client features**: lazy `Mcp-Session-Id` caching, JSON and SSE (`text/event-stream`) response parsing, single automatic retry on expired session (`400`/`404`), and credential-safe error formatting.
- **Offline no-key onboarding message** directing users to generate a free API key (1,000 calls/month) at `https://aiot.do/en/account` and follow `https://aiot.do/en/docs/mcp-guide`.
- **Distribution & directory manifests**: `pyproject.toml`, `Dockerfile` (Python 3.12-slim), `glama.json`, `server.json` (MCP Registry schema `2025-12-11`), `smithery.yaml`, and MIT `LICENSE`.
- **Automated tests** (`tests/test_server.py`) covering offline stdio `initialize`/`tools/list`, no-key `tools/call`, JSON/SSE parsing, and expired-session retry logic.
- **Community health & CI**: `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, and `.github/workflows/ci.yml`.

[1.0.0]: https://github.com/pzb5090/aiot-mcp-server/releases/tag/v1.0.0
