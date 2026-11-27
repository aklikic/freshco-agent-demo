# Solace Agent Mesh — DX Feedback

> What we found building a complete Agent Mesh solution with Claude Code as the harness.
> Every item is grounded in a real friction point from `setup-log.md`.

## Context

We built the FreshCo Stock-out Firefighter demo end-to-end: event design (EP MCP) →
queues (Broker MCP) → agents + workflow + toolsets + entrypoint (sam CLI) → HITL →
evals (sam eval). ~90% harness-driven, ~10% manual (account creation, API keys, visual verification).

## What works well

- **Broker MCP (60 tools)** — queue creation, subscription management, all from Claude Code
- **Event Portal MCP** — domain/event/schema CRUD works (AsyncAPI export is broken — see below)
- **sam config plan/apply** — declarative config is solid, deploy sequence is clear
- **sam eval** — workflow evaluation (Early Access) with LLM judge, 5/5 pass on our dataset
- **sam toolset init** — scaffolding saves hours vs writing from scratch
- **Built-in skills (30)** — excellent content inside the desktop app
- **HITL** — approval cards work in interactive sessions, `--hil-auto-approve/--hil-deny` for testing
- **Desktop app Activities** — full agent trace with tool calls, timing, token usage
- **Local-to-production path** — same `sam config apply`, same broker config, same queues.
  What runs on the desktop deploys to Solace Cloud with multi-region HA, RBAC, budgets.
  Almost zero ops — the platform manages scaling, broker infrastructure, and agent runtime.
- **CI/CD foundations** — `--target` + `SAM_PLATFORM_TOKEN` for environment promotion,
  `sam eval run --threshold` exits non-zero (designed for pipelines), `sam doctor` for
  connectivity preflight, `sam config pull` to export live state. See [ci-cd.md](ci-cd.md).

## Friction points

### Critical (blocked development)

| # | Problem | Impact | Our workaround |
|---|---------|--------|----------------|
| 1 | **Token invalidation** — org-level session exclusivity. Concurrent API clients using different tokens invalidate each other. The EP MCP server holding an active session caused REST API calls (even with a different token) to fail with `4000_215 "Your permissions have changed"`. Creating broker services or EP objects also invalidated tokens. | Required 4+ token regenerations during setup. Most disruptive DX issue. Blocked automation flows completely. | Separate tokens per consumer (`SOLACE_EP_TOKEN` for EP MCP, `SOLACE_CLOUD_TOKEN` for REST API). Wrapper script (`scripts/ep-mcp.sh`) sources `.env` as single source of truth. Even with separate tokens, concurrent sessions still conflict. |
| 2 | **STR sandbox blocks host filesystem** — custom tools can't access local files. `execute_sql_query` only in K8s STR, not desktop. | Any data-driven tool fails in desktop. | Stubbed tools with hardcoded demo data. |
| 3 | **HITL config sticky across agents** — `toolsetConfigs.hil` persists and leaks to other agents sharing the same toolset. | Eval runs fail. Can't toggle HITL. | Separate eval agent (no toolset) + eval workflow. |

### Significant (added friction)

| # | Problem | Impact | Our workaround |
|---|---------|--------|----------------|
| 4 | **No Agent Mesh MCP server** — Broker MCP has 60 tools, EP MCP has CRUD. Agent Mesh has zero MCP tools. | Claude Code must shell out to `sam` CLI and parse text output. No structured responses, no tool discovery. | Built skill with CLI reference docs (`references/sam-cli.md`) listing exact commands and expected output. Works but clunky. |
| 5 | **30 built-in skills locked in desktop app** — `sam-agent-design`, `sam-workflow-design`, `sam-a2a-agent-design`, `sam-test-harness`, `sam-concepts`, `sam-best-practices`, `sam-docs`, and 23 more. Excellent content. | External AI assistants (Claude Code, Cursor, Copilot) have no grounding. ~8 deploy iterations to get our first workflow passing. | Built our own skill (21 files). 60% unique content, 40% addendum to built-in. |
| 6 | **A2A proxy not declarative config** | Can't manage full mesh as code. | Deferred A2A. Native agent instead. |
| 7 | **AsyncAPI export broken in EP MCP** — the `getAsyncApiForApplicationVersion` tool calls a deprecated endpoint (`/asyncApi`, removed Jan 2026). The replacement (`/exports/asyncAPI`) exists in the Cloud API but isn't exposed in the MCP server. Returns 404. | Can't export event designs from harness. EP MCP can create but not export. | Local script (`scripts/generate-asyncapi.py`) generates AsyncAPI from EP data. |

### Minor (workaround exists)

| # | Problem | Our workaround |
|---|---------|----------------|
| 8 | `log_message` builtin not in desktop STR | Replaced with agent node |
| 9 | `sam` not on PATH after install | Manual alias |
| 10 | Model `apiBase` not in schema example | Trial and error |
| 11 | `developer` as both serviceTypeId and serviceClassId | Documented valid combos |
| 12 | HITL requires interactive session — entrypoint-triggered workflows run as `system:default` with no user session, so HITL approval cards have nowhere to appear. Tool executes without gating. Related: [HITL incompatible with evals](#remaining-gap-hitl-incompatible-with-evals-and-scheduled-tasks). | Demo HITL via desktop app chat; event-driven flow via entrypoint separately. For production: Slack/Teams entrypoint has a session. |
| 13 | Manifest variables > env (can't override) | Use env only, not manifest variables block |
| 14 | `output_schema_override` on workflow nodes, not agent YAML | Documented in constitution |

## Suggestions (ranked by impact)

### Quick wins (one quarter)

1. **Publish built-in skills as external agent-plugins** — the content exists, just needs
   packaging. Biggest single DX improvement.
2. **Fix token invalidation** — tokens should survive org state changes.
3. **HITL config isolation** — per-agent, not per-toolset. Clear on remove.
4. **Add `apiBase` to model schema example** — `sam config schema example model` is misleading.
5. **Add `sam` to PATH** in desktop installer.

### Medium term (two quarters)

6. **Agent Mesh MCP server** — structured JSON responses for agent/workflow/eval operations.
7. **Fix STR sandbox for desktop** — ship `execute_sql_query` binary or allow filesystem access.
8. **A2A proxy as declarative config kind** — manage full mesh as code.
9. **Fix AsyncAPI export in EP MCP** — replacement endpoint not exposed.

### Longer term

10. **`sam toolset invoke`** — test tools locally outside the sandbox.
11. **`sam workflow test`** — test individual workflow paths without full deploy.

## CI/CD considerations

See [docs/ci-cd.md](ci-cd.md) for the full CI/CD pipeline guide (stages, environment
promotion, rollback, GitHub Actions example).

Agent Mesh has solid CI/CD foundations: environment promotion (`--target` + `SAM_PLATFORM_TOKEN`),
eval as CI gate (`--threshold`, exits non-zero), headless evals (`--url`), config-as-code
(`plan`/`apply`/`pull`), and reproducible deploys (`${VAR}` substitution).

### Remaining gap: HITL incompatible with evals and scheduled tasks

HITL is configured per-tool in toolset YAML (`hil.require_approval: true`). When a tool is
gated, it blocks for human approval. This works in interactive sessions (desktop app chat,
CLI with `--hil-auto-approve` / `--hil-deny`).

But in unattended contexts — evals (`sam eval run`), scheduled tasks, entrypoint-triggered
workflows — there's no human to approve. The behavior:
- **Scheduled tasks:** HITL causes the run to fail.
- **Entrypoint-triggered workflows:** HITL is silently skipped (tool executes ungated).
- **Evals:** HITL blocks the eval run. `--hil-auto-approve` works for `sam task send` but
  is not available on `sam eval run`.

The `toolsetConfigs.hil` setting is per-toolset, not per-agent or per-environment. So enabling
HITL for production means it's also enabled for evals — unless you create a separate eval agent
that doesn't use the toolset (our workaround).

- **Current workaround:** separate eval agent (no toolset, hardcoded "approved" response) +
  separate eval workflow. Two agents, two workflows for the same logic.
- **What would help:** per-environment HITL toggle (`hil.enabled: ${HITL_ENABLED}`), or
  `--skip-hitl` flag on `sam eval run`, or HITL scoped per-agent instead of per-toolset.

## Competitive context

Agent Mesh's governance + event-driven + eval combination is unique — no competitor
(LangGraph, Bedrock AgentCore, Azure AI Foundry) has all three. The gap is **developer reach**:
the skills and MCP that make this accessible beyond the desktop app.
