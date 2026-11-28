# Agent Mesh Development Constitution

> Distilled from building the FreshCo Stock-out Firefighter demo.
> Every rule comes from a real failure or friction point encountered during development.
> This document feeds into the Agent Mesh skill (T61) and SDD proposal (T62).

## 1. Project structure

### Declarative config repo
```
mesh/
├── manifest.yaml              # name, target.url, resources
├── models/                    # kind: model
├── agents/                    # kind: agent
├── workflows/                 # kind: workflow
├── toolsets/                  # kind: toolset (metadata .yaml + source dir)
│   ├── <name>.yaml            # toolset metadata header
│   └── <name>/src/            # scaffolded by sam toolset init
└── entrypoints/               # kind: entrypoint
```

### Manifest rules
- Use `resources:` for listing resources, NOT `platform:` (that's for settings)
- `target.url: http://localhost:8800` for the desktop app
- Model configs MUST include `apiBase` — not shown in `sam config schema example model`

## 2. Agents

### System prompt
Follow the 5-section pattern: role, expertise, behavior, constraints, skill references.
Autonomous agents (workflow nodes): "You operate autonomously. Do not ask for clarification."

### Structured output
- Agents return **free text by default** — the LLM decides the format
- For workflow nodes: use `output_schema_override` on the **workflow node**, not the agent YAML
- The agent `kind: agent` config does NOT have an `outputSchema` field
- Always pair with `validation_max_retries: 2`
- Use `enum` for categorical fields (severity, decision)
- Keep schemas flat — deeply nested schemas fail more often

### HITL (Human-in-the-Loop)
- Configure via `toolsetConfigs` on the **agent YAML** (toolset YAML `spec.config.hil` didn't work in desktop)
- Use **unprefixed** tool name (`submit_transfer`, not `transfer-tools__submit_transfer`)
- `require_approval: true` gates every call to that tool
- `approval_message` uses Go template syntax: `{{.param_name}}`
- HITL only works on **agent** tool calls — workflow `type: tool` nodes bypass it
- Route approval-needing tools through `type: agent` workflow nodes

**HITL requires an interactive user session:**
- Works: desktop app chat, CLI `sam task send`, orchestrator-triggered workflow
- Does NOT work: event mesh entrypoint (background, `system:default`, no session)
- For demo: trigger workflow via desktop app chat to show HITL approval card
- For production: use Slack/Teams entrypoint (has interactive session)

**Testing:**
- Approve: `sam task send --hil-auto-approve` (single command)
- Deny: `sam task send` (blocks) → `sam task send --hil-deny <file>` (2-step)
- Agent may retry after denial — tune prompt: "if denied, return denied immediately"

### Model config
- `modelProvider` references a model by name — the model must exist and have a valid API key
- Configure API keys in the desktop app Models UI, not just in YAML
- `authConfig.api_key: ${VAR}` resolves at `sam config apply` time, not runtime

## 3. Toolsets

### Scaffolding
Always start with: `sam toolset init <name> --lang python`
Never write toolset files from scratch — the structure is non-obvious.

### Python tool pattern (confirmed working)
```python
from sam_tool_sdk import SandboxToolContextFacade, ToolResult, tool_cli

def my_tool(param: str, ctx: SandboxToolContextFacade) -> ToolResult:
    """Tool description shown to the LLM.
    Args:
        param: Description shown to the LLM.
    """
    ctx.send_status("working...")
    return ToolResult.ok(json.dumps({"result": "value"}))

cli = tool_cli(my_tool)
```

### Multiple tools in one toolset
- Use separate `tool_cli()` per function, NOT `provider_cli` with `DynamicToolProvider`
- `DynamicToolProvider.register_tool` has a subclass decorator issue — only last tool registers
- Each tool needs its own entry point in `pyproject.toml [project.scripts]`
- Each tool needs its own entry in `manifest.yaml`
- `__init__.py` must re-export ALL cli entry points

### Type annotations drive schema
- `param: str` → `{"type": "string"}` — rejects objects
- `param: dict` → `{"type": "object"}` — accepts objects
- `param: list[str]` → `{"type": "array", "items": {"type": "string"}}`
- Mismatch between annotation and actual data = tool invocation failure

### STR sandbox constraints
- **NO host filesystem access** — can't read files from your Mac
- **NO network access** — can't call external APIs or brokers
- Tools must be self-contained — use hardcoded/stub data or built-in connectors
- `execute_sql_query` STR binary (supports SQLite) only in production/K8s STR, NOT desktop
- For production: use SQL connector (PostgreSQL/MySQL) or the K8s STR

### Build and deploy
- `sam toolset validate` checks schema discovery only, doesn't invoke tools
- Clear STR cache when source changes: `rm -rf ~/Library/Application Support/sam/data/solace-agent-mesh/str-runtime/toolsets/<name>`
- Clear build cache: `rm -rf toolsets/<name>/src/dist`
- Build uses `SAM_TOOL_TARGET_OS` and `SAM_TOOL_TARGET_ARCH` for manual builds
- `sam config apply` sets these automatically

## 4. Workflows

### Node types and tools
- `tools:` and `toolsets:` go inside `appConfig:`, NOT `spec:`
- Toolset tools are registered as `<toolset-name>__<tool-name>` (double underscore)
- Built-in tools (e.g. `log_message`) may NOT be available in desktop STR
- Tool nodes NEVER retry — by design, no retry contract for tools

### Data flow between nodes
- Template refs: `{{node_id.output.field}}` — field must exist in the agent's structured output
- Use `{{workflow.input.field}}` for data from the original event, not `{{agent.output.field}}`
- Tool input key names MUST match the tool function's parameter names exactly
- Use `coalesce` in `output_mapping` after a switch to pick whichever branch ran

### input_schema (critical for event-driven)
- Without `input_schema`: JSON payload goes to `workflow.input.text` as a string
- With `input_schema` matching payload fields: available as `workflow.input.storeId` etc.
- Always declare `input_schema` for event-driven workflows

### Error handling
- `retry_strategy` on agent nodes: `limit`, `retry_policy` (Always/OnFailure/OnError), `backoff`
- `validation_max_retries` on nodes with `output_schema_override`
- `on_exit`: `on_failure` → logs/alerts, `on_success` → audit confirmation
- `workflow_timeout` and `default_node_timeout` prevent runaway executions
- Error chain: schema retry → agent retry → exit handler → entrypoint nack → broker redelivery → DMQ

### Switch (conditional routing)
- Switch targets MUST include the switch node in `depends_on`
- Use `coalesce` in output_mapping after switch
- `default` catches unmatched conditions — always set it

## 5. Entrypoints

### Event mesh entrypoint
- Connects Agent Mesh to an external Solace broker
- `existingQueueName` for pre-provisioned queues (recommended — you control the queue config)
- `targetWorkflowName` for workflow targets (not `targetAgent`)
- `inputExpression: "input.payload:"` delivers the payload to the workflow
- `acknowledgmentPolicy.mode: on_completion` — ack only after workflow succeeds
- `onFailure.action: nack` → broker redelivers on workflow failure

### Identity
- Entrypoint-triggered tasks run as `system:default`, NOT the logged-in user
- Desktop app Activities: uncheck "Show my sessions only" to see entrypoint tasks

## 6. Solace Cloud API

### Token management
- **Never ask users to paste tokens into chat** — always instruct them to add tokens directly to `.env`
- `.env` is the single source of truth for all credentials (if using git, add to .gitignore; never commit)
- Tokens have org-level session exclusivity — concurrent clients using different tokens can conflict
- Use separate tokens: `SOLACE_EP_TOKEN` (EP MCP) + `SOLACE_CLOUD_TOKEN` (REST API)
- Use a wrapper script (`scripts/ep-mcp.sh`) that sources `.env` as single token source
- Token regeneration required after org state changes (create broker, create EP objects)

### Broker provisioning
- REST API: `POST https://api.solace.cloud/api/v0/services`
- `serviceTypeId: "developer"`, `serviceClassId: "developer"` — both same value
- Developer tier: 100 clients, 100 queues, 25 GB storage, 2 GB/month network

## 7. Testing pyramid

Two test types: **deterministic** (does it work?) and **eval** (is it good?).

### Deterministic tests (correctness)
```
Level 1: Unit test tools       sam toolset validate (schema only)
Level 2: Unit test agents      sam task send --agent <name> with known input
Level 3: HITL paths            sam task send --hil-auto-approve / --hil-deny <file>
Level 4: Integration workflow  sam task send to orchestrator with workflow
Level 5: E2E local             sam task send → workflow → all agents → result
Level 6: E2E remote broker     simulator → broker → entrypoint → workflow
```

### Eval tests (quality)
```
Level 1: Agent eval            sam eval with agent-level dataset + evaluators
Level 2: Workflow eval          sam eval with targetWorkflow + Workflow Path evaluator
Level 3: Model comparison      sam eval with models field (Gemini Pro vs Flash)
```

### Eval + HITL workaround
- HITL nodes fail immediately in eval (by design — no human in CI)
- toolsetConfigs HITL is sticky/leaky across agents sharing a toolset (platform bug)
- **Working pattern:** separate eval agent (no toolset, returns hardcoded "approved") +
  separate eval workflow + experiment targets the eval workflow
- Two agents: `approval-agent` (HITL) + `approval-agent-eval` (no tools)
- Two workflows: `stockout-firefighter` (production) + `stockout-firefighter-eval` (eval)

### Stub data completeness
- All SKUs in test cases MUST have matching stub data
- Missing stub data returns 0 → agent sees "safe" when it should see "at risk"
- Failure looks like a prompt quality issue but is actually data incompleteness

### HITL deterministic testing
- Approve: `sam task send --hil-auto-approve --agent approval-agent "..."` → decision=approved
- Deny: `sam task send --agent approval-agent "..."` (blocks) → `sam task send --hil-deny <file>` → decision=denied
- Workflow HITL: nodes that request input **fail immediately** during eval — test via agent-level
- For CI: use `--hil-auto-approve` to test the approve path; deny requires 2-step manual test

### CI pipeline scope
- Level 1: `sam toolset validate` — fast, no LLM
- Level 2-3 (deterministic): `sam task send` with known inputs — uses LLM but deterministic assertions
- Level 1-2 (eval): `sam eval` — uses LLM, fuzzy matching
- Level 4-6: not in CI — needs running services

### Current gaps in testing
- No `sam toolset invoke` for testing tools with real data outside sandbox
- No `sam workflow test` for testing individual paths without full deploy
- `sam toolset validate` checks schema only, doesn't invoke
- No way to test workflow data mappings without deploy + run
- HITL deny path requires 2-step test (send + deny) — no single-command deny test

## 8. Deploy sequence

```
1. sam config plan              validate config, build toolsets
2. sam config apply             create/update resources
   → models first
   → toolsets (upload + build + discovery)
   → agents (create + deploy — requires toolsets ready)
   → workflows (create + deploy — requires toolsets ready)
   → entrypoints (create + deploy)
3. Discovery must reach "ready" before agent/workflow deploy
4. If discovery fails: clear STR cache, re-apply
```

### Desktop app specifics
- Platform API: `http://localhost:8800`
- STR env vars via `~/Library/Application Support/sam/.env`
- Restart app to pick up new env vars
- Built-in skills at `~/Library/Application Support/sam/data/solace-agent-mesh/str-runtime/skills/`
- 30 built-in skills — not exposed externally
