# Setup log — Phase 0

> Tracking the onboarding experience step by step. Each step records what worked,
> what was manual, and what friction we hit. This feeds into the SDD proposal (T62)
> as real evidence of the developer experience.

## Setup steps

| # | Step | Method | Time | Friction / Notes |
|---|------|--------|------|-----------------|
| 1 | Install Agent Mesh desktop app | CLI (`curl \| sh`) | ~1 min | Smooth. Downloaded DMG, installed to /Applications automatically. Printed alias instruction for `sam` CLI. |
| 2 | Verify `sam --version` | CLI | 5 sec | v2.588.1. Need to add alias or use full path: `/Applications/Solace Agent Mesh.app/Contents/MacOS/sam-desktop` |
| 3 | Create Solace Cloud account | Browser (manual) | | Only step that truly requires a browser — no API without an account first |
| 3b | Create API token | Browser (Account → Token Management) | | Needed for REST API / EP MCP. One-time manual step. |
| 4 | Create cloud broker service | **Could be CLI** (`REST API` or `sc` CLI or Terraform) | | Initially assumed browser-only — actually automatable with API token! |
| 5 | Note broker connection details | REST API (`GET /services/{id}`) | ~1 min | All extracted programmatically — host, ports, creds, VPN |
| 5b | MQTT round-trip test | Python `paho-mqtt` → cloud broker | ~5 sec | PASS: publish to `test/freshco/ping`, received back. Broker is live. |
| 6 | Run `sam init` — connect Gemini | CLI (interactive) | | |
| 7 | Test Agent Mesh with a prompt | CLI (`sam task send`) | | |
| 8 | Install Broker MCP server | `go install github.com/SolaceProducts/solace-broker-mcp/cmd/server@latest` | ~30 sec | Installs as `~/go/bin/server`. Requires Go. |
| 8b | Create Broker MCP config | Write `broker-mcp-config.yaml` | ~2 min | Gotcha: `msg_vpn` is not a valid field — just use `url` + `auth`. Config uses `${VAR}` substitution from `.env`. |
| 8c | Test Broker MCP server | Start server + test | ~1 min | 54 tools loaded (write tools enabled). Server uses SSE transport, not plain HTTP POST. |
| 9 | Add Broker MCP to Claude Code | `claude mcp add solace-broker --transport http http://localhost:9090/mcp -s project` | ~5 sec | Creates `.mcp.json` in project root. Server must be running separately. |
| 10 | Test Broker MCP (read-only prompt) | Claude Code | ~5 sec | PASS: `list-queues` returned 0 queues (empty broker). 54 tools available. |
| 11 | Install EP MCP server | `uvx` (auto-downloads on first use) | ~5 sec | Prerequisite: `uv` package manager (`curl -LsSf https://astral.sh/uv/install.sh \| sh`) |
| 12 | Add EP MCP to Claude Code | Edit `.mcp.json` — stdio transport with env `SOLACE_API_TOKEN` | ~2 min | Gotcha: `claude mcp add` with `-e` flag puts token in args, not env. Had to edit `.mcp.json` manually. |
| 13 | Test EP MCP (read-only prompt) | Claude Code | ~5 sec | PASS: `getApplicationDomains` returned 0 domains (fresh account). |
| 14 | Install Solace agent skills | | | Skipping for now — messaging skills not needed until Phase 2 |
| 15 | Test messaging skill fires on prompt | | | Deferred to Phase 2 |

## Detailed step log (for SDD / skills reference)

### Step 1: Install Agent Mesh desktop app
```bash
curl -fsSL https://raw.githubusercontent.com/SolaceProducts/solace-agent-mesh/main/install/install.sh | sh
```
- Downloads DMG, installs to `/Applications/Solace Agent Mesh.app`
- Prints alias instruction: `alias sam='"/Applications/Solace Agent Mesh.app/Contents/MacOS/sam-desktop"'`
- Full path to CLI: `/Applications/Solace Agent Mesh.app/Contents/MacOS/sam-desktop`
- Version installed: 2.588.1

### Step 2: Verify sam CLI
```bash
"/Applications/Solace Agent Mesh.app/Contents/MacOS/sam-desktop" --version
# sam version 2.588.1
```

### Step 3: Solace Cloud account
- Manual: https://console.solace.cloud/login/new-account
- Trial = Enterprise-100 for 30 days
- Left nav shows: Designer, Catalog, Runtime Event Manager, KPI Dashboard, Micro Integrations, Cluster Manager, Mesh Manager, Insights

### Step 3b: Create API token
- Manual: Account (top right) → Token Management → Create token
- Need: full permissions (services, Event Portal, SEMP)
- Token is a JWT, store in `.env` as `SOLACE_CLOUD_TOKEN`

### Step 4: Create broker service (from terminal!)
**Discovery: list available datacenters**
```bash
curl -s -H "Authorization: Bearer $SOLACE_CLOUD_TOKEN" \
  "https://api.solace.cloud/api/v0/datacenters" | python3 -c "
import sys, json
data = json.load(sys.stdin)['data']
eu = [d for d in data if d.get('continent') == 'Europe' and d.get('available') and 'developer' in d.get('supportedServiceClasses', [])]
for d in eu:
    print(f'{d[\"id\"]:40} {d[\"displayName\"]}')"
```
Result: 16 EU datacenters available. We picked `aks-westeurope` (Netherlands).

**Discovery: list service types and classes**
```bash
curl -s -H "Authorization: Bearer $SOLACE_CLOUD_TOKEN" \
  "https://api.solace.cloud/api/v0/serviceTypes" | python3 -c "
import sys, json
data = json.load(sys.stdin)['data']
for st in data:
    classes = [sc['id'] for sc in st.get('serviceClasses', [])]
    print(f'{st[\"id\"]:20} classes: {classes}')"
```
Result:
- `free` → `['free']`
- `developer` → `['developer']`
- `enterprise` → `['enterprise-250-nano', 'enterprise-kilo', ...]`
- `enterprise-standalone` → `['enterprise-1k-standalone', ...]`

**Gotcha:** `developer` is its own serviceTypeId, not under `enterprise`. First attempt with
`serviceTypeId: "enterprise", serviceClassId: "developer"` failed with
"No service class with id developer is associated with service type enterprise".

**Create the broker**
```bash
curl -s -X POST \
  -H "Authorization: Bearer $SOLACE_CLOUD_TOKEN" \
  -H "Content-Type: application/json" \
  "https://api.solace.cloud/api/v0/services" \
  -d '{
    "name": "freshco-demo",
    "serviceTypeId": "developer",
    "serviceClassId": "developer",
    "datacenterId": "aks-westeurope",
    "adminState": "start"
  }'
```
Result: `serviceId: uva3r192unq`, `msgVpnName: msgvpn-uva3r192unq`, `creationState: pending`

Developer tier limits:
- Clients: 100
- Queues: 100
- Storage: 25 GB
- Network: 8 Mbps, 2 GB/month

### Step 4b: Token invalidation gotcha
After creating the broker, the original API token returned 401 with
`"Your permissions have changed"` (subCode 4000_215). Had to regenerate the token
in the console. This happens because the org's state changed (new service created)
and the token's permission snapshot became stale.

**DX friction:** no warning that this would happen. The token worked for the create
call but not for subsequent reads. Regenerating fixed it.

### Step 5: Get connection details (from terminal)
```bash
source .env && curl -s -H "Authorization: Bearer $SOLACE_CLOUD_TOKEN" \
  "https://api.solace.cloud/api/v0/services/$SOLACE_SERVICE_ID" | python3 -c "
import sys, json
d = json.load(sys.stdin)['data']
# Messaging protocols
for mp in d.get('messagingProtocols', []):
    for ep in mp.get('endPoints', []):
        print(f'{mp[\"name\"]:20} {ep[\"name\"]:30} {ep[\"uris\"][0]}')
# Client credentials
print(f'Username: {d.get(\"MSG_USER\", \"solace-cloud-client\")}')
"
```

Connection details extracted programmatically:
- MQTT: `ssl://mr-connection-cs19ck9bps5.messaging.solace.cloud:8883`
- SMF: `tcps://mr-connection-cs19ck9bps5.messaging.solace.cloud:55443`
- SEMP: `https://mr-connection-cs19ck9bps5.messaging.solace.cloud:943`
- VPN: `msgvpn-uva3r192unq`
- Client: `solace-cloud-client` / (in .env)
- SEMP admin: `msgvpn-uva3r192unq-admin` / (in .env)

Credentials found in different places in the API response:
- Messaging creds: top-level `username`/`password` fields in `messagingProtocols`
- SEMP creds: `username`/`password` in `managementProtocols` where `name == "SEMP"`
- Client usernames: empty `clientUsernames` array (not used for creds — confusing naming)

## DX observations

### What the harness could do
- Install Agent Mesh (curl | sh)
- List datacenters, service types (REST API)
- Create broker service (REST API)
- Get connection details (REST API)
- All from the terminal — no browser needed after initial account + token creation

### What required leaving the terminal
- Create Solace Cloud account (one-time, browser)
- Create API token (one-time, browser)

### Friction points / gaps
1. **Service type/class naming confusion** — `developer` is a serviceTypeId, not a serviceClassId under `enterprise`. Error message was clear but the naming is unintuitive.
2. **No `sam` command for cloud provisioning** — `sam` manages Agent Mesh, but can't create/manage cloud broker services. Need to use the REST API directly.
3. **API not documented in Agent Mesh docs** — the cloud REST API is in the Solace Cloud docs, not linked from the Agent Mesh getting-started flow. A developer following the AM docs wouldn't know they can automate broker provisioning.
4. **Alias needed for sam** — the desktop app installs to /Applications but doesn't add `sam` to PATH. Need to manually add alias.

### Step 6: Agent Mesh desktop app — Gemini setup
- Opened app from Launchpad
- Setup dialog asked for LLM provider → selected Google Gemini
- Entered Gemini API key
- App config stored at `~/Library/Application Support/sam/`
- App includes embedded broker + 30 built-in skills

### Steps 8-9: Broker MCP server
```bash
# Install (requires Go)
go install github.com/SolaceProducts/solace-broker-mcp/cmd/server@latest
# Binary lands at ~/go/bin/server

# Config: broker-mcp-config.yaml
# Key fields: mcp_client_auth.mode, enable_write_tools, brokers.{name}.url, brokers.{name}.auth
# Gotcha: no msg_vpn field — VPN is implied by the SEMP auth user

# Start server (must be running before Claude Code connects)
source .env && export SOLACE_SEMP_USERNAME SOLACE_SEMP_PASSWORD && \
  CONFIG_FILE=./broker-mcp-config.yaml ~/go/bin/server

# Add to Claude Code
claude mcp add solace-broker --transport http http://localhost:9090/mcp -s project
```

### Steps 11-12: Event Portal MCP server
```bash
# Install uv (prerequisite)
curl -LsSf https://astral.sh/uv/install.sh | sh

# No pre-install needed — uvx downloads on first use
# Add to Claude Code via .mcp.json (stdio transport):
{
  "solace-event-portal": {
    "type": "stdio",
    "command": "~/.local/bin/uvx",
    "args": ["--from", "solace-event-portal-designer-mcp", "solace-ep-designer-mcp"],
    "env": { "SOLACE_API_TOKEN": "<your-token>" }
  }
}

# Gotcha: claude mcp add with -e flag puts token in args, not env. Edit .mcp.json manually.
# Gotcha: .mcp.json contains secrets — add to .gitignore
```

### Major discovery: Agent Mesh desktop ships with built-in skills

The desktop app (v2.588.1) includes **30 built-in skills** at
`~/Library/Application Support/sam/data/solace-agent-mesh/str-runtime/skills/`.

Key skills relevant to our demo:

| Skill | What it does | Has references? |
|-------|-------------|-----------------|
| `sam-agent-design` | Agent instruction writing, HITL, modes, model selection | Yes |
| `sam-workflow-design` | Workflow YAML, node types, retry/timeout, anti-patterns | Yes |
| `sam-a2a-agent-design` | A2A proxy design, when proxy vs MCP vs native | No (inline) |
| `sam-test-harness` | Generate test plans, run tests, produce recommendations | Yes (tools) |
| `sam-concepts` | Component types, agent anatomy, tool ecosystem | Yes |
| `sam-best-practices` | Decision frameworks, component selection, pitfalls | Yes |
| `sam-docs` | Full official docs (architecture, config, dev, deploy) | Yes (large) |
| `sam-build-apply` | Apply config changes (tool-based) | Yes (tools) |
| `sam-skill-design` | How to author custom skills | Yes |
| `sam-event-mesh-design` | Event mesh patterns | Yes |

**Impact on T61:** Our planned Agent Mesh skill (T61) overlaps significantly with these
built-in skills. The built-in `sam-agent-design`, `sam-workflow-design`, and `sam-a2a-agent-design`
already cover agent config, workflow YAML, HITL patterns, and A2A proxy setup.

**What T61 should become:** Instead of duplicating built-in skills, T61 should:
1. Document what's already built-in (this discovery)
2. Fill gaps the built-in skills don't cover (evals, token budgets, `sam` CLI reference)
3. Add a delegation layer: "for agent design → use built-in `sam-agent-design`"
4. Focus on the CLI interaction patterns (`sam eval`, `sam config`, `sam task send`)

**What T62 (SDD proposal) should note:** Solace already ships design skills inside the
desktop app. The gap is that these are only available inside Agent Mesh's own AI builder,
not exposed as Claude Code / Cursor / Copilot skills via the agent-plugins repo. Making
them available as external skills would immediately close the DX gap we identified.

### Suggestions for Solace (feed into T62)
1. `sam cloud create-broker` command — wrap the REST API so developers don't need to discover it separately
2. `sam cloud list-services` / `sam cloud get-connection` — same for connection details
3. Consistent naming: `developer` as both type and class is confusing. Document the valid combinations clearly.
4. Desktop installer should offer to add `sam` to PATH (or shell profile)
5. **Token invalidation is org-level, not token-level** — the "permissions have changed"
   (4000_215) error happened 4 times. Root cause: when the EP MCP server (stdio process)
   holds an active session, curl calls with a **different token** get rejected too. It's
   not per-token — it's per-org session exclusivity. Fix: use separate tokens for EP MCP
   and REST API (`SOLACE_EP_TOKEN` + `SOLACE_CLOUD_TOKEN`), and use a wrapper script
   (`scripts/ep-mcp.sh`) that sources `.env` so tokens are managed in one place.
   Even with separate tokens, concurrent sessions may still conflict. This is the single
   most disruptive DX issue.
6. **AsyncAPI export endpoint removed from EP MCP** — the `getAsyncApiForApplicationVersion`
   tool calls a deprecated endpoint (removed Jan 2026). The replacement
   (`/exports/asyncAPI`) isn't exposed in the MCP server. Had to generate AsyncAPI specs
   locally from event/schema data (`scripts/generate-asyncapi.py`). Another EP MCP gap.
6. **AsyncAPI export endpoint removed from EP MCP** — the `getAsyncApiForApplicationVersion`
   tool calls a deprecated endpoint (removed Jan 2026). The replacement
   (`/exports/asyncAPI`) isn't exposed in the MCP server. Had to generate AsyncAPI specs
   locally from event/schema data (`scripts/generate-asyncapi.py`).
7. **`sam config plan/apply` toolset discovery expects `sam-tool-sdk` Python packaging** —
   raw `.py` files with custom `invoke()` functions don't work. Toolsets require:
   - `pyproject.toml` with `sam-tool-sdk` dependency
   - Python functions decorated with `tool_cli` from `sam_tool_sdk`
   - `build.sh` to install deps into the toolset
   - `manifest.yaml` declaring each tool's runtime and executable
   Scaffold with: `sam toolset init <name> --lang python`
   This was not obvious from the docs — the declarative config guide shows the directory
   layout but not the Python tool authoring contract. The scaffold command is the best
   way to discover the correct structure.
8. **Model config requires `apiBase`** — the model YAML needs `apiBase` for Gemini
   (e.g. `https://generativelanguage.googleapis.com/v1beta`). The `sam config schema example model`
   doesn't show this required field.
9. **A2A proxy is not a declarative config kind** — external agents must be managed via UI or
   REST API (`/api/v2/platform/remoteAgents`), not `sam config`. This means you can't fully
   manage the mesh as code — the cross-framework interop piece requires the desktop app.
10. **Publish built-in skills as external agent-plugins** — the `sam-agent-design`, `sam-workflow-design`,
   etc. skills are excellent but locked inside the desktop app. Exporting them to SolaceProducts/agent-plugins
   would give Claude Code / Cursor / Copilot users the same grounding. This is the biggest quick win.

## Phase 4 — Agent & workflow config (detailed log)

### Declarative config repo structure (discovered)
```
mesh/                          # config repo root
├── manifest.yaml              # required: name, target.url, resources
├── models/
│   └── gemini-pro.yaml        # kind: model, spec.provider, spec.modelName, spec.apiBase
├── agents/
│   └── impact-agent.yaml      # kind: agent, spec.systemPrompt, spec.modelProvider, spec.toolsets
├── workflows/
│   └── stockout-firefighter.yaml  # kind: workflow, spec.appConfig.nodes/tools/toolsets
└── toolsets/
    ├── inventory-tools.yaml   # kind: toolset metadata header
    └── inventory-tools/
        └── src/               # scaffolded by `sam toolset init`
            ├── pyproject.toml # depends on sam-tool-sdk
            ├── build.sh       # installs deps
            ├── manifest.yaml  # declares tools, runtime, executable
            └── src/inventory_tools/
                ├── __init__.py
                └── __main__.py  # tool functions using @tool_cli
```

### Key commands discovered
```bash
# Scaffold config repo layout
sam config schema layout

# Get example config for any kind
sam config schema example agent
sam config schema example workflow
sam config schema example toolset

# Get full field reference
sam config schema show workflow
sam config schema show agent
sam config schema manifest

# Scaffold a Python toolset with correct structure
sam toolset init <name> --lang python [path]
# → creates .yaml metadata + src/ with pyproject.toml, build.sh, manifest.yaml, scaffold code

# Plan (dry run) — validates everything
sam config plan                     # auto-detects manifest.yaml in cwd
sam config plan -m path/to/manifest.yaml

# Apply — creates/updates/deploys
sam config apply

# Desktop app platform URL
http://localhost:8800              # the declarative config API endpoint
```

### Manifest structure (correct format)
```yaml
kind: manifest
name: freshco-stockout-firefighter
target:
  url: http://localhost:8800       # desktop app platform API
resources:                         # NOT under "platform:" — that's for settings
  models:
    - gemini-pro
  agents:
    - impact-agent
  workflows:
    - stockout-firefighter
  toolsets:
    - inventory-tools
```
Gotchas:
- `resources:` not `platform:` for resource lists
- `target.url` required — desktop app serves on port 8800
- Model requires `apiBase` field (not shown in `sam config schema example model`)

### Agent config pattern
```yaml
kind: agent
name: impact-agent
description: "Min 10 chars"
spec:
  systemPrompt: |
    Five-section instruction: role, expertise, behavior, constraints, skills
  modelProvider:
    - gemini-pro           # must match a configured model name
  toolsets:
    - inventory-tools      # references toolset by name
```

### Workflow config pattern
```yaml
kind: workflow
name: stockout-firefighter
description: "Min 10 chars"
spec:
  appConfig:               # everything workflow-specific lives here
    toolsets:              # toolsets go INSIDE appConfig, not at spec level
      - transfer-tools
    tools:                 # individual tool declarations also inside appConfig
      - tool_type: builtin
        tool_name: log_message
    nodes:
      - id: assess_impact
        type: agent
        agent_name: impact-agent
        input:
          event: "{{workflow.input}}"
      - id: route
        type: switch
        depends_on: [assess_impact]
        cases:
          - condition: "'{{assess_impact.output.severity}}' == 'high'"
            node: high_path
        default: low_path
    output_mapping:
      result:
        coalesce:
          - "{{high_path.output}}"
          - "{{low_path.output}}"
```
Gotchas:
- `tools:` and `toolsets:` go inside `appConfig:`, not `spec:`
- Switch target nodes must include switch node in `depends_on`
- Use `coalesce` in `output_mapping` after a switch

### Python toolset pattern (sam-tool-sdk)
```python
# src/inventory_tools/__main__.py
from sam_tool_sdk import SandboxToolContextFacade, ToolResult, tool_cli

def query_inventory(store_id: str, skus: list[str], ctx: SandboxToolContextFacade) -> ToolResult:
    """Query current stock for SKUs at a store.
    Args:
        store_id: Store ID (e.g. '042')
        skus: List of SKU codes
    """
    # ... SQL query logic ...
    return ToolResult.ok(json.dumps(result))

cli = tool_cli(query_inventory)
if __name__ == "__main__":
    cli()
```
Gotchas:
- Must use `sam_tool_sdk` — raw Python files with `invoke()` don't work
- `SandboxToolContextFacade` parameter is injected at runtime, excluded from schema
- Type annotations → JSON Schema (reflected by SDK)
- Docstring Args section → parameter descriptions for LLM
- Build step required: `./build.sh` or `sam config apply` builds automatically

### `sam config apply` results (first attempt)
- Model created but failed: `apiBase` required for Gemini
- Toolsets created but discovery failed: raw .py files not executable as binaries
- Agents created but failed: model dependency not met
- Workflow created but deploy failed: toolset not ready
- After fixing model apiBase: model OK
- After scaffolding toolsets with `sam toolset init`: correct structure, needs tool rewrite

### Additional toolset findings (during rewrite)

**`provider_cli` requires a DynamicToolProvider class, not bare functions:**
- `provider_cli(func1, func2)` → TypeError — takes 1 positional arg
- `provider_cli(MyClass)` where `MyClass(DynamicToolProvider)` with `@DynamicToolProvider.register_tool` → only last tool registers (decorator registers on base class, not subclass)
- **Working pattern:** use `@SubClass.register_tool` but subclass must be defined before decorator usage — chicken-and-egg problem

**Simpler pattern that works: one `tool_cli` per tool, multiple entry points:**
```python
# __main__.py
query_inventory_cli = tool_cli(query_inventory)
query_sales_rates_cli = tool_cli(query_sales_rates)
```
```toml
# pyproject.toml
[project.scripts]
query-inventory = "inventory_tools:query_inventory_cli"
query-sales-rates = "inventory_tools:query_sales_rates_cli"
```
```yaml
# manifest.yaml
tools:
  query_inventory:
    runtime: python
    executable: python/bin/query-inventory
```
Each tool gets its own `--schema` and invocation. STR discovers each independently.

**`__init__.py` must re-export all cli entry points** — not just the default.

**`build.sh` requires env vars:** `SAM_TOOL_TARGET_OS` and `SAM_TOOL_TARGET_ARCH` for manual builds. `sam config apply` sets these automatically.

**Build output goes to `dist/python/`**, not `dist/darwin-arm64/python/` as I initially expected.

**Toolset discovery must succeed before agents can deploy:**
- `sam config apply` creates agents first, then tries to deploy them
- If toolset discovery is `failed`, agent deploy is rejected with "tool package not ready"
- Fix: clear STR cache (`rm -rf ~/Library/Application Support/sam/data/solace-agent-mesh/str-runtime/toolsets/<name>`) and re-apply
- Once discovery is `ready`, touch agent YAML to trigger re-deploy

**STR cache invalidation is manual:**
- The STR caches toolset binaries in `~/Library/Application Support/sam/data/solace-agent-mesh/str-runtime/toolsets/`
- Updating source and re-applying sometimes uses the stale cached binary
- Safe fix: delete the STR toolset directory + `dist/` directory, then re-apply
- `sam config apply` doesn't automatically clear the STR cache on toolset update

**Discovery runs the default entry point, not per-tool executables:**
- STR discovers tools by running `python/bin/<toolset-name> --schema`
- This is the default entry point from `pyproject.toml`, not the individual tool executables
- With multiple tools using separate `tool_cli` entry points, the default entry point must still work for discovery
- Alternative: use `DynamicToolProvider` class with `provider_cli` for multi-tool (but `register_tool` decorator has subclass issues)

**Working multi-tool pattern (confirmed):**
```python
# __main__.py — separate tool_cli per function
query_inventory_cli = tool_cli(query_inventory)
query_sales_rates_cli = tool_cli(query_sales_rates)
cli = query_inventory_cli  # default for discovery
```
```toml
# pyproject.toml — multiple entry points
[project.scripts]
query-inventory = "inventory_tools:query_inventory_cli"
query-sales-rates = "inventory_tools:query_sales_rates_cli"
```
```yaml
# manifest.yaml — one entry per tool
tools:
  query_inventory:
    runtime: python
    executable: python/bin/query-inventory
```
```python
# __init__.py — must re-export ALL cli entry points
from .__main__ import query_inventory_cli, query_sales_rates_cli
cli = query_inventory_cli
```

**Agent deploy sequence:**
1. `sam config apply` creates model → toolsets (upload + build + discovery) → agents → workflow
2. Discovery must reach `ready` before agents referencing that toolset can deploy
3. Workflow deploy requires all referenced toolsets to be `ready`
4. If discovery times out, re-apply after STR processes the upload
5. Successful deploy log: `* agent-name  deploy (deploy) completed`

**Toolset tool names are prefixed in workflows:**
- Toolset tools are registered as `<toolset-name>__<tool-name>` (double underscore)
- e.g. `transfer-tools__publish_transfer_requested`, not `publish_transfer_requested`
- Workflow `type: tool` nodes must use the prefixed name
- Built-in tools (like `log_message`) are NOT prefixed
- Error message helpfully lists all registered names

**Model API key must be configured in the platform, not just .env:**
- Declarative config model with `authConfig.api_key: ${GEMINI_API_KEY}` requires the env var at `sam config apply` time
- Alternatively, configure the API key manually in the Agent Mesh desktop app Models UI
- The UI-configured key is stored server-side (redacted via API) and survives re-applies
- Our approach: configured gemini-pro API key manually in the desktop app Models UI

**Manual steps performed by user (not automated):**
- Created Solace Cloud account (browser)
- Created 4+ API tokens (browser — recurring due to invalidation)
- Configured Gemini API key in Agent Mesh desktop app Models UI
- Verified agents visible in desktop app

**End-to-end test: workflow invoke via orchestrator**
```bash
sam task send --insecure "Run the stockout-firefighter workflow with this event: {...}"
```
- First attempt: failed — GEMINI_API_KEY not set (model authConfig was empty)
- After manual API key config in UI: "Agent reported error" at assess_impact node
- Likely cause: STR sandbox can't access SQLite DB file (FRESHCO_DB_PATH not in STR env, or file path not accessible from sandbox)
- The STR runs tools in an isolated process — needs env vars and file access configured

**STR env vars via SAM home .env:**
- The desktop app loads `~/Library/Application Support/sam/.env` into the STR process
- Added `FRESHCO_DB_PATH=/absolute/path/to/freshco.db` there
- Requires app restart to pick up new env vars
- This is the correct way to pass config to toolset tools in the desktop app

**Agent activity visualization (confirmed working):**
- Desktop app Activities view shows full agent trace
- Shows LLM tool decisions, parallel calls, arguments, timing
- ImpactAgent correctly called query_inventory + query_sales_rates in parallel
- LLM passed correct store_id and SKUs
- Potential issue: LLM passed timestamps as strings to query_sales_rates instead of hour integers — tool parameter descriptions need to be clearer about expected format

**STR sandbox cannot access host filesystem:**
- Tools run in isolated sandbox — no access to files on the host Mac
- SQLite DB at `/Users/alan/.../freshco.db` invisible to sandbox
- `execute_sql_query` STR binary (supports SQLite) only ships in production/K8s STR, not desktop
- **Solution: stub tools with hardcoded demo data** — no DB needed, runs cleanly in sandbox
- For production: use SQL connector (PostgreSQL/MySQL) or the K8s STR with `execute_sql_query`

**ImpactAgent end-to-end test PASSED (stubbed tools):**
- Correctly identified milk and bread as at-risk (perishable, projected stock below reorder point)
- Beer and soap correctly identified as safe
- Severity classified as "high" (perishable SKUs at risk)
- Tool calls: query_inventory + query_sales_rates in parallel
- Total time: ~30 seconds

**Workflow data flow — key lessons learned:**

1. **Agent output is free text by default.** Without `output_schema_override` on the
   workflow node, the agent returns whatever the LLM generates. The workflow can't
   reliably reference fields like `{{node.output.fieldName}}`. Fix: add
   `output_schema_override` + `validation_max_retries: 2` to every agent node
   whose output is consumed by downstream nodes.

2. **`output_schema_override` goes on workflow nodes, not agent YAML.** The agent
   declarative config (`kind: agent`) does NOT have an `outputSchema` field. Structured
   output is configured per-node in the workflow's `appConfig.nodes[]`.

3. **Template references must match actual output fields.** `{{assess_impact.output.storeId}}`
   fails if the agent returns `{atRiskSkus, safeSkus, severity}` with no `storeId`. Use
   `{{workflow.input.storeId}}` to reference data from the original input instead.

4. **Tool parameter names must match exactly.** The workflow `input:` key name must match
   the tool function's parameter name. `proposal` ≠ `proposal_json`. The SDK validates
   parameter names against the function signature.

5. **Tool type annotations drive SDK validation.** `proposal_json: str` rejects a dict
   passed from the workflow. Use `proposal_json: dict` when the workflow passes an object.
   The SDK reflects Python type annotations into JSON Schema — `str` → `{"type": "string"}`,
   `dict` → `{"type": "object"}`.

6. **Toolset tool names are prefixed in workflows.** Tools from toolsets are registered as
   `<toolset-name>__<tool-name>` (double underscore). Workflow `type: tool` nodes must use
   the prefixed name. Built-in tools (like `log_message`) are NOT prefixed.

**Full E2E workflow completed:**
- ShipmentDelayed → ImpactAgent (severity=high) → switch → ReplenishmentAgent
  (store 017, EUR 44) → ApprovalAgent (approved) → publish TransferRequested (TRF-E1C3A7)
- Total iterations to get workflow passing: ~8 deploy cycles
- Main blockers: STR sandbox (filesystem/network), output schema, param name mismatches,
  tool name prefixing, type annotation strictness

**sam task send CLI timeout:**
- Default timeout is 2 minutes — too short for multi-tool agent calls
- Use `--timeout 5m` for longer operations
- The agent continues running in the platform even after CLI timeout

**HITL wired and tested (both approve and deny):**
- `hil.require_approval: true` in toolset YAML under `spec.config.hil.<tool_name>`
- Use **unprefixed** tool name in toolset config (`submit_transfer`, not `transfer-tools__submit_transfer`)
- Prefixed name is what the platform registers; unprefixed is what the toolset config expects
- Approve test: `sam task send --hil-auto-approve` → auto-approves inline
- Deny test: `sam task send` (blocks) → `sam task send --hil-deny <request_file>` (denies)
- The HITL gate shows all tool args, custom approval message, timeout
- On deny: tool never executes, agent receives denial, sets decision="denied"
- On approve: tool executes normally, agent gets result

**HITL requires an interactive user session:**
- HITL approval card appears when triggered from: desktop app chat, CLI `sam task send`, orchestrator
- HITL does NOT gate when triggered from: event mesh entrypoint (background, no session)
- Entrypoint-triggered workflows run as `system:default` with no interactive session → HITL silently passes through
- For demo: trigger workflow via desktop app chat or CLI, NOT via entrypoint, to show HITL
- For production: use Slack/Teams entrypoint which has an interactive session
- This is a critical architectural constraint: event-driven + HITL requires a human-facing entrypoint

**Agent retry on HITL denial:**
- When HITL denies, the agent receives the denial but may retry the tool call
  if the prompt says "MUST call submit_transfer"
- After multiple denials, the workflow cancels
- Fix: tune prompt to accept denial on first try — "if submit_transfer is denied, return denied immediately"

**Eval framework — complete findings:**

sam eval run workflow:
- `targetWorkflow` in experiment config targets a deployed workflow
- Dataset uses CSV sidecar with `prompt` and `expected_response` columns
- Workflow examples: prompt column contains the JSON payload (matches input_schema)
- LLM judge evaluator: grades response quality with choice scores (excellent/acceptable/poor/fail)
- Built-in evaluators available: `Workflow Path` (route check), `Output Facts` (output check)
- `sam eval run <experiment> --url http://localhost:8800` triggers the run
- Results show per-example pass/fail + overall pass rate

HITL in eval — the problem and workaround:
- HITL nodes fail immediately in eval: "A node asked for human input"
- toolsetConfigs HITL is sticky — leaks across agents sharing a toolset (platform bug)
- Variable-based toggle (${HITL_ENABLED}) doesn't work: manifest variables > env precedence
- Even after clearing toolsetConfigs from all agents, HITL still triggered on shared toolset
- **Working workaround:** separate eval agent with NO toolset — returns hardcoded "approved"
- Two agents: `approval-agent` (production, with HITL) + `approval-agent-eval` (eval, no tools)
- Two workflows: `stockout-firefighter` (production) + `stockout-firefighter-eval` (eval)
- One experiment: `stockout-regression` targets the eval workflow

Stub data lesson:
- Incomplete stub data causes failures that look like agent quality issues
- All SKUs in test cases MUST have matching stub data (inventory + sales rates + source store)
- SHP-HIGH-003 (6 SKUs) failed as "poor" because 4 SKUs had no sales rates → 0 projected sales
- After adding complete stub data: 5/5 pass, 100%, all excellent

**HITL config is sticky/leaky across agents sharing a toolset (platform bug):**
- Setting `toolsetConfigs.hil` on agent A persists on the platform
- Clearing it from YAML and re-applying warns "clears toolsetConfigs"
- But a NEW agent B using the same toolset STILL triggers HITL
- Both agents show `toolsetConfigs: []` and toolset shows `config: {}`
- Yet `hil-approval` requests are generated during eval
- This is a platform bug — HITL state leaks across agents via shared toolset
- Workaround: use a separate toolset for eval, or don't use HITL tools in eval agent

**Deterministic vs eval testing distinction:**
- **Deterministic:** tests the mechanical flow — approve → TransferRequested, deny → TransferDenied
  Tested with `--hil-auto-approve` and `--hil-deny` flags
- **Eval:** tests quality — are the right SKUs identified? Is severity correct?
  Uses `sam eval` with datasets and LLM-as-judge
- Both needed: deterministic for correctness, eval for quality

**Entrypoint-triggered workflows run as `system:default`:**
- Activities view in desktop app has "Show my sessions only" checked by default
- Entrypoint-triggered workflows use `userID=system:default`, not `sam_dev_user`
- Uncheck the filter to see event-driven workflow executions
- `sam task send` workflows appear as `sam_dev_user` — different identity

**`log_message` builtin not available in desktop STR:**
- The `log_message` tool needs an STR binary that's not in the desktop app
- Fix: replace `type: tool` log node with a `type: agent` node or remove it
- Other builtins may also be unavailable in desktop — test before using

**Workflow `input_schema` required for entrypoint JSON payloads:**
- Without `input_schema`, the JSON payload goes to `workflow.input.text` as a string
- With `input_schema` matching the payload fields, they're available as `workflow.input.storeId` etc.
- This is critical for event-driven workflows — template refs like `{{workflow.input.storeId}}` only work with `input_schema`

## Workflow error handling patterns (confirmed working)

**Schema validation retries (`validation_max_retries`):**
- Set on agent nodes via `output_schema_override` + `validation_max_retries: 2`
- When LLM output doesn't match schema, Agent Mesh tells the LLM "output didn't match" and retries
- After 1 + 2 retries = 3 attempts, the node fails

**Transient failure retries (`retry_strategy`):**
- Set per-node or at workflow level
- Policies: `OnFailure` (agent error only), `OnError` (timeout/system only), `Always` (both)
- Exponential backoff: `duration`, `factor`, `max_duration`
- **Tool nodes NEVER retry** — by design, no retry contract for tools
- Tool failures fail the workflow; entrypoint nack → broker redelivery is the retry path

**Exit handlers (`on_exit`):**
- `on_failure`: runs when any node fails (after retries exhausted)
- `on_success`: runs on clean completion
- `on_cancel`: runs on workflow cancellation
- `always`: runs regardless
- Exit handler nodes can read `{{workflow.error.message}}` and `{{workflow.status}}`
- Use for audit logging, alerting, cleanup

**Timeouts:**
- `workflow_timeout: "5m"` — total workflow duration cap
- `default_node_timeout: "2m"` — per-node timeout
- Entrypoint `acknowledgmentPolicy.timeoutSeconds: 600` — total time before nack

**Error chain:**
```
LLM returns bad schema → validation_max_retries (2 retries)
  → still fails → retry_strategy (2-3 retries with backoff)
    → still fails → on_exit.on_failure handler logs error
      → workflow fails → entrypoint nacks message
        → broker redelivers → workflow retries from scratch
          → after max redeliveries → DMQ
```

## Testing pyramid — lesson learned

We built tools → agents → workflow → entrypoint and tested mostly E2E. This made debugging
hard — when the workflow failed, was it the tool, the agent prompt, the data mapping, or
the entrypoint? Each failure required digging through logs.

**What we should have done (and should bake into the SDD process):**

```
Level 1: Unit test tools       — does query_inventory return the right data?
                                  Test: run tool binary with --schema + invoke with test args
                                  Blocker: STR sandbox makes local tool testing hard
                                  Fix: sam toolset validate (schema only), need a tool invoke test mode

Level 2: Unit test agents      — does ImpactAgent classify severity correctly?
                                  Test: sam task send --agent <name> with known input
                                  Verify: output matches expected (structured output via output_schema)

Level 3: Integration workflow  — does the DAG route correctly through all paths?
                                  Test: sam task send to orchestrator with workflow name
                                  Verify: each path (low/medium/high) produces correct output

Level 4: E2E local             — does the entrypoint + workflow + tools work together?
                                  Test: sam task send → workflow → all agents → result
                                  Verify: end-to-end result matches spec

Level 5: E2E remote broker     — does the event-driven flow work with the cloud broker?
                                  Test: simulator → broker → entrypoint → workflow
                                  Verify: event consumed, workflow triggered, result correct
```

**What should run in CI pipeline (Phase 5):**
- Level 1: `sam toolset validate` (schema check — fast, no LLM)
- Level 2: `sam eval` with eval dataset (agent behavior — uses LLM, slower)
- Level 3: `sam eval` with workflow test cases (integration — uses LLM)
- Level 4-5: not in CI — too slow, needs running broker + entrypoint

**Current gaps in Agent Mesh testing support:**
1. No `sam toolset invoke` command for local tool testing outside sandbox
2. No `sam workflow test` command for testing individual paths without full deploy
3. `sam toolset validate` only checks schema, doesn't invoke with test data
4. `sam eval` is the only structured test framework, but it's LLM-dependent (non-deterministic)
5. No way to test workflow data mappings (`{{node.output.field}}`) without deploying and running

**Desktop app platform API ports:**
- `localhost:8800` — platform API (declarative config, agents, workflows)
- `localhost:8090` — unknown (returns 404 for /api/v2)
- `localhost:57056` — internal (non-HTTP protocol)
