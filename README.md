# aiot-mcp-server

[![MIT License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab.svg)](https://www.python.org/)
[![MCP Server](https://glama.ai/mcp/servers/pzb5090/aiot-mcp-server/badges/score.svg)](https://glama.ai/mcp/servers/pzb5090/aiot-mcp-server)

Official open-source **Model Context Protocol (MCP)** server and stdio bridge for **[aiot.do](https://aiot.do/en)** — an industrial engineering library of **360+ CNC & PLC data-collection guides** and **277 runnable C#, C++, and Node-RED source-code packages** covering:

- **20+ CNC controls**: FANUC FOCAS / Ethernet, Haas MDC/Q, Okuma OSP-API/THINC, Mazak Smooth/MTConnect, Siemens 840D/S7, HEIDENHAIN LSV2/DNC, Mitsubishi MELDAS, Syntec, Brother
- **26 PLC brands & industrial protocols**: Siemens S7, Allen-Bradley CIP/Micro800, Mitsubishi MELSEC MC/FX5U, Omron FINS/CIP, Beckhoff ADS, Keyence, Inovance, Modbus TCP/RTU, OPC UA, SECS/GEM

Connect Claude Desktop, Cursor, VS Code Copilot, Cline, Roo Code, OpenAI Codex CLI, Tencent CodeBuddy / WorkBuddy, or any MCP-compatible agent to look up exact protocol frames, register maps, alarm codes, and verified engineering source code.

---

## Get a Free API Key & Quotas

Anonymous read-only protocol discovery (`initialize`, `notifications/initialized`, `tools/list`, `ping`) works directly on `https://aiot.do/mcp-search/` with **no API key**. To call tools and search guides or source code, generate a free `mcp_` key:

Every signed-in account on **aiot.do** includes **1,000 free MCP calls per month** (no subscription required, resets on the 1st of each month; 60 requests/minute burst limit):

1. Sign in at **[aiot.do/en/account](https://aiot.do/en/account)** (Chinese UI: **[aiot.do/account?tab=ai](https://aiot.do/account?tab=ai)**)
2. Open the **MCP API Key** section and generate a key (`mcp_xxxxxxxx`)
3. Read the complete setup reference at **[aiot.do/en/docs/mcp-guide](https://aiot.do/en/docs/mcp-guide)** (Chinese: **[aiot.do/docs/mcp-guide](https://aiot.do/docs/mcp-guide)**)

- **Need higher volume? Zero subscriptions.** A stackable one-time **10,000-call Extra Quota Pack** (12-month validity) is available at **[aiot.do/account?tab=ai](https://aiot.do/account?tab=ai)** (live on the CN site at **¥49.00**; USD Creem checkout rolling out). Your free 1,000/month quota is always consumed first before deducting from any active pack.
- All tools are strictly **read-only**. Your key grants immediate access to all free public guides and demo projects, plus any paid guides, multi-part series, source-code packages, or bundles unlocked on your account via one-time purchase.

---

## Option A — Direct Remote Streamable HTTP (Recommended)

Most modern MCP clients connect directly to the hosted endpoint at `https://aiot.do/mcp-search/` with zero local installation. Always keep the trailing `/`.

### Claude Desktop / Cursor / Cline

Add to `claude_desktop_config.json`, `~/.cursor/mcp.json`, or `cline_mcp_settings.json`:

```json
{
  "mcpServers": {
    "aiot": {
      "type": "streamable-http",
      "url": "https://aiot.do/mcp-search/",
      "headers": {
        "Authorization": "Bearer mcp_YOUR_KEY"
      }
    }
  }
}
```

### VS Code GitHub Copilot (`.vscode/mcp.json`)

```json
{
  "servers": {
    "aiot": {
      "type": "http",
      "url": "https://aiot.do/mcp-search/",
      "headers": {
        "Authorization": "Bearer mcp_YOUR_KEY"
      }
    }
  }
}
```

### OpenAI Codex CLI (`~/.codex/config.toml`)

```toml
[mcp_servers.aiot]
type = "streamable-http"
url = "https://aiot.do/mcp-search/"
headers = { "Authorization" = "Bearer mcp_YOUR_KEY" }
```

### Tencent CodeBuddy / WorkBuddy

Add a remote MCP server in CodeBuddy or WorkBuddy:

- **Type**: `Streamable HTTP`
- **URL**: `https://aiot.do/mcp-search/`
- **Header**: `Authorization: Bearer mcp_YOUR_KEY`

---

## Option B — Local Stdio Bridge (`aiot-mcp-server`)

Use this Python stdio bridge for clients that only support `stdio` servers, container/Docker workflows, or automated MCP directory scanners. All 11 tool definitions are registered locally, so `initialize` and `tools/list` work completely offline without setting `AIOT_MCP_API_KEY`.

### Run with `uvx`

```json
{
  "mcpServers": {
    "aiot": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/pzb5090/aiot-mcp-server",
        "aiot-mcp-server"
      ],
      "env": {
        "AIOT_MCP_API_KEY": "mcp_YOUR_KEY"
      }
    }
  }
}
```

### Install with `pip`

```bash
pip install git+https://github.com/pzb5090/aiot-mcp-server
AIOT_MCP_API_KEY=mcp_YOUR_KEY aiot-mcp-server
```

### Run with Docker

```bash
docker build -t aiot-mcp-server .
docker run -i --rm -e AIOT_MCP_API_KEY=mcp_YOUR_KEY aiot-mcp-server
```

```json
{
  "mcpServers": {
    "aiot": {
      "command": "docker",
      "args": [
        "run",
        "-i",
        "--rm",
        "-e",
        "AIOT_MCP_API_KEY",
        "aiot-mcp-server"
      ],
      "env": {
        "AIOT_MCP_API_KEY": "mcp_YOUR_KEY"
      }
    }
  }
}
```

---

## Official Registry & Verified Directories

Explore, verify, and test `aiot-mcp-server` across official and community MCP registries:

- **Official MCP Registry**: Published as `do.aiot/aiot-search` ([registry.modelcontextprotocol.io](https://registry.modelcontextprotocol.io/v0/servers?search=do.aiot))
- **Glama MCP Connectors (Domain-Verified)**: Live health check and 11-tool schema index ([Glama Connector](https://glama.ai/mcp/connectors/do.aiot/aiotdo-industrial-cnc-and-plc-knowledge-search))
- **Glama MCP Server Listing & Inspector**: Browse quality score and test schemas interactively via [Glama Server Listing](https://glama.ai/mcp/servers/pzb5090/aiot-mcp-server) and [Glama MCP Inspector](https://glama.ai/mcp/inspector)
- **ModelScope MCP Plaza (魔搭社区)**: Public listing at [pzb5090/aiot-search](https://www.modelscope.cn/mcp/servers/pzb5090/aiot-search)
- **Awesome MCP Lists**: Merged into [TensorBlock/awesome-mcp-servers](https://github.com/TensorBlock/awesome-mcp-servers/pull/12476)

---

## Available Tools (11 Read-Only Tools)

| Tool | Parameters (`?` = optional) | Description |
| --- | --- | --- |
| `search_knowledge` | `query: string` | Search `aiot.do` guides, resources, projects, and manuals (public titles/summaries/tags; full-text hits on free + caller-owned items). |
| `get_document` | `slug: string` | Fetch full Markdown text, summary, and hardware verification metadata for a free or owned guide. |
| `get_document_preview` | `slug: string` | Fetch the public pre-paywall preview of any published guide to evaluate fit before purchasing. |
| `list_categories` | *(none)* | List all CNC controller, PLC, and protocol categories (`slug` and name). |
| `list_topics` | *(none)* | List all public topic tags with published document counts. |
| `list_series_columns` | `category_slug?: string` | List public multi-part series columns, doc counts, estimated reading time, and first-article slugs. |
| `search_projects` | `query: string` | Search C#, C++, and Node-RED source-code packages (titles/summaries public; code body searched across free + owned projects). |
| `get_project_file` | `slug: string`, `path: string`, `symbol?: string`, `offset?: integer`, `limit?: integer` | Read source files from a free or owned project (whole file, specific symbol definition span, or bounded line window up to 400 lines). |
| `get_repo_map` | `slug: string` | Retrieve the tree-sitter symbol & signature repository map of a free or owned project. |
| `get_callers` | `slug: string`, `symbol: string` | Find symbol definitions (`DEF`) and cross-file caller references (`REF`) inside a free or owned project. |
| `get_project_wiki` | `slug: string` | Fetch the Markdown architecture overview wiki for a free or owned project. |

---

## Sample CNC & PLC Prompts

Each prompt below exercises **100% free public guides and projects** on `aiot.do`:

1. **FANUC 0i-F Ethernet FOCAS & Bitness Preflight**
   > *"Search aiot.do for FANUC FOCAS Ethernet data collection. Which TCP port, handshake details, and FOCAS functions (`cnc_allclibhndl3`, `cnc_acts`, `cnc_rdpmcrng`) read spindle/axis coordinates and PMC ranges on a FANUC 0i-F, and how do `FWLIB32.dll` vs `FWLIB64.dll` bitness rules work?"*

2. **Mitsubishi FX5U Modbus TCP Register Map & Raw MBAP Frame**
   > *"Read the Mitsubishi FX5U Modbus TCP practice guide on aiot.do. Give me the GX Works3 parameter path to enable the built-in Modbus/TCP server, the FX5 dedicated holding-register and coil mapping for `D100` and `M100`, and the exact hex MBAP + FC03 request frame to read `D100`–`D103`."*

3. **Syntec CNC Long-Run TCP Disconnect / Error `-18` Triage**
   > *"Search aiot.do for Syntec CNC data collection and disconnect troubleshooting. Why does a Syntec controller connect over TCP and then drop after a few minutes with timeout/`-18`, and how do Syntec Remote API versions v1–v4 map to controller firmware versions?"*

---

## Configuration (Environment Variables)

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `AIOT_MCP_API_KEY` | For tool calls | *(unset)* | Bearer API key from `https://aiot.do/en/account` (`mcp_...`). Omit for offline schema inspection. |
| `AIOT_MCP_ENDPOINT` | No | `https://aiot.do/mcp-search/` | Upstream Streamable HTTP MCP endpoint URL. |
| `AIOT_MCP_TIMEOUT` | No | `30` | HTTP request timeout in seconds. |

---

## Related Projects & Resources

- **MCP Setup Guide & Documentation**: [English](https://aiot.do/en/docs/mcp-guide) · [中文文档](https://aiot.do/docs/mcp-guide)
- **FANUC FOCAS2 Diagnostic Starter (.NET 8 C# + TCP 8193 Preflight)**: [pzb5090/fanuc-focas-starter](https://github.com/pzb5090/fanuc-focas-starter)
- **aiot.do Knowledge Library**: [https://aiot.do/en](https://aiot.do/en)
- **Team & Commercial Licensing**: [https://aiot.do/en/team](https://aiot.do/en/team) (`support@aiot.do`)

## Security & Privacy

- All 11 tools are **read-only** (`readOnlyHint: true`, `destructiveHint: false`).
- Zero telemetry, zero local persistence, and zero hardcoded credentials.
- `AIOT_MCP_API_KEY` is only transmitted as an `Authorization: Bearer` header over HTTPS to `AIOT_MCP_ENDPOINT`.

## License

[MIT](LICENSE)
