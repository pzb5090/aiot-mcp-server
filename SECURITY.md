# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| `1.0.x` | Yes |
| `< 1.0` | No |

## Reporting a Vulnerability

Please report security vulnerabilities privately by emailing **`support@aiot.do`** instead of opening a public GitHub issue.

Include the following details when possible:

- Affected component or version (`aiot-mcp-server` or `https://aiot.do/mcp-search/`)
- Reproduction steps or proof of concept
- Potential impact and suggested remediation, if known

Do **not** include live `AIOT_MCP_API_KEY` values or personal account tokens in reports or public issues. We will acknowledge and triage reports promptly and coordinate disclosure once a fix is ready.

## Security & Privacy Model

- **Strictly read-only tools**: All 11 MCP tools are registered with read-only annotations (`readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`, `openWorldHint: true`) and cannot modify or delete data on `aiot.do`.
- **Credential handling**: `AIOT_MCP_API_KEY` (format: `mcp_xxxxxxxx`) is read from the process environment and sent only in the `Authorization: Bearer` header over HTTPS to `AIOT_MCP_ENDPOINT` (default: `https://aiot.do/mcp-search/`).
- **Zero local persistence & zero telemetry**: This bridge does not write API keys, prompts, or responses to disk and sends no analytics or telemetry.
- **No-key offline inspection**: `initialize` and `tools/list` run locally without any API key, so MCP clients and directory scanners can inspect all tool schemas safely.
- **Error redaction**: Upstream HTTP error formatting avoids echoing your API key in error output.
