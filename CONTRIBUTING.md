# Contributing to `aiot-mcp-server`

Thank you for helping improve `aiot-mcp-server`, the open-source stdio-to-Streamable-HTTP MCP bridge for **[aiot.do](https://aiot.do/en/docs/mcp-guide)**.

## Development Setup

Requires **Python 3.10+**.

```bash
git clone https://github.com/pzb5090/aiot-mcp-server.git
cd aiot-mcp-server
python -m venv .venv
source .venv/bin/activate  # On Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## Running Tests & Offline Smoke Check

Run the test suite:

```bash
pytest -v
```

Verify the offline stdio bridge without `AIOT_MCP_API_KEY`:

```bash
env -u AIOT_MCP_API_KEY python - <<'PY'
import json, subprocess, sys

proc = subprocess.Popen(
    [sys.executable, "-m", "aiot_mcp_server.server"],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
)
reqs = [
    {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "smoke", "version": "1.0"}}},
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
]
replies = {}
for msg in reqs:
    proc.stdin.write(json.dumps(msg) + "\n")
    proc.stdin.flush()
    if "id" in msg:
        while msg["id"] not in replies:
            line = proc.stdout.readline().strip()
            if not line:
                break
            obj = json.loads(line)
            if "id" in obj:
                replies[obj["id"]] = obj
proc.stdin.close()
stderr = proc.stderr.read()
proc.wait(timeout=15)
assert proc.returncode == 0, stderr
tools = replies[2]["result"]["tools"]
assert len(tools) == 11, len(tools)
print(f"OK: {len(tools)} tools")
PY
```

## Keeping the 11-Tool Schema in Sync

All 11 tools registered in `src/aiot_mcp_server/server.py` mirror the upstream read-only endpoint at `https://aiot.do/mcp-search/`. When updating tool definitions, parameters, or docstrings:

1. Update the tool wrapper in `src/aiot_mcp_server/server.py`.
2. Update `EXPECTED_TOOLS` in `tests/test_server.py` (exact parameter names and required fields).
3. Update the tool table in `README.md` and record the change in `CHANGELOG.md`.
4. Check `server.json`, `glama.json`, and `smithery.yaml` if environment variables, version, or endpoint metadata change.

Preserve dual SDK compatibility across **`mcp 1.x` (`FastMCP`)** and **`mcp 2.x` (`MCPServer`)** in `_create_server()` and `_readonly_tool_kwargs()`.

## Submitting Pull Requests

- Keep tools strictly **read-only** (`readOnlyHint: true`, `destructiveHint: false`).
- Never commit secrets, live `AIOT_MCP_API_KEY` tokens, internal URLs, or private IP addresses.
- Run `pytest -v` and confirm the offline stdio smoke check passes before opening a PR.
- Keep commits focused and describe any schema or behavior changes clearly.

By contributing, you agree that your contributions are licensed under the [MIT License](LICENSE).
