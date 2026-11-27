# Solace Agent Mesh — SDD & DX Improvement Proposal

> Based on building the FreshCo Stock-out Firefighter demo end-to-end with
> Claude Code + Solace Agent Mesh + MCP servers. Every recommendation is
> grounded in a real friction point documented in `docs/sdd/setup-log.md`.

## Part 1 — The DX coverage gap

### Current state

| Layer | Skill exists? | MCP exists? | CLI? |
|-------|--------------|-------------|------|
| **Messaging** (broker, queues, topics) | Yes — `solace-application-development`, `solace-topic-best-practices` | Yes — Broker MCP (GA, 54 tools) | — |
| **Event design** (schemas, apps, domains) | No | Yes — EP MCP (EA) | — |
| **Agentic** (agents, workflows, A2A, evals) | **No** (externally) | **No** | Yes — `sam` CLI |

The agentic layer — Solace's newest and most differentiating product — has
no external skills and no MCP server. Developers building Agent Mesh solutions
in Claude Code, Cursor, or Copilot have zero grounding.

### What we could do from the harness vs. what required manual work

| Task | Harness (Claude Code) | Manual |
|------|----------------------|--------|
| Create broker service | REST API (automated) | Account + token creation (browser) |
| Design events/schemas | EP MCP | — |
| Create queues/subscriptions | Broker MCP | — |
| Write agent/workflow YAML | Claude Code (no grounding — guessing) | — |
| Deploy agents/workflows | `sam config apply` via Bash | — |
| Run evals | `sam eval run` via Bash | — |
| Configure HITL | YAML + `sam config apply` | Verify in desktop app |
| Test HITL approve/deny | `sam task send --hil-auto-approve/--hil-deny` | — |

### The 30 built-in skills that exist but aren't published

The desktop app ships 30 skills including `sam-agent-design`, `sam-workflow-design`,
`sam-a2a-agent-design`, `sam-test-harness`, `sam-concepts`, `sam-best-practices`, and
`sam-docs`. These are excellent — comprehensive, well-structured, with SKILL.md routers
and reference files.

**But they're only available inside the Agent Mesh desktop app's own AI builder.**
Claude Code, Cursor, and Copilot users don't get this grounding.

## Part 2 — Proposed skill architecture

### Design principle
Separate skill plugin, same repo (`SolaceProducts/agent-plugins`), following the
identical pattern as `solace-messaging-skills`.

### Why layered, not monolithic
| Concern | Messaging skills | Agentic skills |
|---------|-----------------|----------------|
| Audience | Messaging developer | AI/agent engineer |
| Output | JCSMP/Python application code | YAML config + Python tools |
| Change velocity | Stable (JCSMP hasn't changed) | Fast (3 runtime generations) |
| Dependencies | Broker only | Broker + Agent Mesh + LLM |

### Proposed package (4 skills)
```
solace-agent-mesh-skills/
├── solace-agent-development/     # agent YAML, prompts, structured output
├── solace-workflow-patterns/     # DAG design, nodes, HITL, error handling
├── solace-agent-mesh-governance/ # evals, experiments, budgets, RBAC
└── solace-agent-mesh-cli/        # sam commands, flags, output formats
```

Each skill: SKILL.md router + `references/` folder + lazy loading + WebFetch.
Delegation: "for topic design → `solace-topic-best-practices`; for queues → Broker MCP."

### Quick win
Publish the existing 30 built-in skills as external agent-plugins. The content
exists — it just needs to be adapted to the agent-plugins format. This is the
single highest-impact improvement for developer experience.

## Part 3 — Proposed SDD loop

### What we did manually
```
spec.md → PLAN.md → tasks.md → implement → sam eval → iterate
```
Claude Code was the harness. Each step required manual coordination.

### What exists today
- `sam eval` — eval gate (strong, workflow eval in Early Access)
- `sam config plan/apply` — infrastructure as code (good)
- Agent/workflow YAML — declarative config (good)
- Built-in skills — design guidance (good, but locked in desktop)

### Proposed additions

```mermaid
flowchart LR
    S[spec.yaml] -->|scaffold| C[sam scaffold]
    C -->|validate| V[sam validate]
    V -->|test| E[sam eval]
    E -->|gate| D[sam deploy]
    D -->|monitor| M[Conformance drift]
    M -.->|feedback| S
```

| Addition | What it does | Effort |
|----------|-------------|--------|
| `spec.yaml` format | Standard for declaring agent behaviors + event contracts | Medium |
| `sam validate` | Checks implementation matches spec (topics, tools, schemas) | Medium |
| `sam scaffold` | Generates agent/workflow YAML from spec | Low (LLM-powered) |
| Conformance dashboard | Shows which spec criteria pass/fail across lifecycle | High |

## Part 4 — DX friction points (from real build)

### Critical (blocks development)

| # | Problem | Impact | Our workaround |
|---|---------|--------|----------------|
| 1 | **Token invalidation** — org-level session exclusivity. Concurrent API clients using different tokens invalidate each other. | Required 4+ token regenerations during setup. Most disruptive DX issue. | Separate tokens per consumer (`SOLACE_EP_TOKEN` for EP MCP, `SOLACE_CLOUD_TOKEN` for REST API). Wrapper script (`scripts/ep-mcp.sh`) sources `.env` as single source of truth. |
| 2 | **STR sandbox blocks host filesystem** — custom tools can't access local files. `execute_sql_query` STR binary only in production/K8s, not desktop. | Tools that need data can't access it. Blocking for any data-driven agent. | Stubbed tools with hardcoded demo data embedded in the Python code. No external file access needed. |
| 3 | **HITL config sticky across agents** — `toolsetConfigs.hil` set on one agent persists and affects other agents using the same toolset, even after clearing. | Eval runs fail because HITL blocks without a human. Can't toggle HITL for testing vs production. | Separate eval agent (no toolset, returns hardcoded "approved") + separate eval workflow. Two agents, two workflows for the same logic. |

### Significant (adds friction)

| # | Problem | Impact | Our workaround |
|---|---------|--------|----------------|
| 4 | **No Agent Mesh MCP server** — Broker MCP has 54 tools; EP MCP has CRUD. Agent Mesh has nothing. | Must shell out to `sam` CLI and parse text output. No structured responses. | Skills with CLI reference docs (`references/sam-cli.md`) guide Claude Code on exact commands and expected output. Works but clunky. |
| 5 | **Built-in skills locked in desktop app** — 30 excellent skills exist but aren't available to external AI coding assistants. | Claude Code/Cursor users guess at config structure. ~8 deploy iterations to get workflow passing. | Built our own skill (`.claude/skills/agent-mesh/`) — 10 reference files. 60% unique content, 40% addendum to built-in skills. |
| 6 | **A2A proxy not declarative config** — must use UI or REST API. | Can't manage the full mesh as code. The cross-framework interop piece is manual. | Deferred A2A (T44). ReplenishmentAgent runs as native Agent Mesh agent. Swap to LangGraph later via UI. |
| 7 | **AsyncAPI export removed from EP MCP** — deprecated endpoint removed Jan 2026, replacement not exposed in MCP server. | Can't export event designs from the harness. | Local script (`scripts/generate-asyncapi.py`) generates AsyncAPI specs from Event Portal data. |

### Minor (workaround exists)

| # | Problem | Our workaround |
|---|---------|----------------|
| 8 | `log_message` builtin not in desktop STR | Replaced with `type: agent` node |
| 9 | `sam` not on PATH after install | Manual alias: `alias sam='"/Applications/Solace Agent Mesh.app/Contents/MacOS/sam-desktop"'` |
| 10 | Model `apiBase` not in schema example | Discovered by trial and error. Documented in constitution. |
| 11 | `developer` as both serviceTypeId and serviceClassId | Documented the valid combinations in setup-log. |
| 12 | HITL requires interactive session (no entrypoint HITL) | Demo HITL via desktop app chat; event-driven flow via entrypoint separately. |
| 13 | Manifest variables take precedence over env (can't override) | Don't put toggleable values in manifest `variables:` block — use env only. |
| 14 | `output_schema_override` goes on workflow nodes, not agent YAML | Documented in constitution and skill. Not obvious from docs. |

## Part 5 — Competitive positioning

| Capability | Agent Mesh | LangGraph | Bedrock AgentCore |
|-----------|-----------|-----------|-------------------|
| Event-driven triggers | Native (entrypoint) | External | EventBridge |
| Deterministic workflows | DAG with switch/decision | StateGraph | Step Functions |
| HITL | Built-in per tool | Manual | Manual |
| Eval framework | Built-in (`sam eval`) | LangSmith (separate) | None |
| Multi-framework | A2A proxy | No | No |
| Governance (budgets, RBAC) | Built-in | None | IAM |
| Developer skills | 30 built-in (locked) | Community docs | AWS docs |

**Agent Mesh's governance + event-driven + eval combination is unique.**
No competitor has all three. The gap is developer reach — the skills and
MCP that make this accessible to the broader developer community.

## Part 6 — Skill distribution: standalone → domain extension

The current skill operates in **standalone mode** — it drives the full SDD workflow
(specify → plan → tasks → implement → test → eval) and provides Solace Agent Mesh
domain knowledge. This works for immediate use but reinvents the SDD workflow.

**For wider distribution**, the skill should be restructured as a **domain extension**
that plugs into a standard SDD framework (e.g. SpecKit or similar). The framework
drives the workflow (phases, human gates, exit conditions, conformance) while the
skill provides only the Solace-specific grounding:

```
┌──────────────────────────────┐
│  SDD Framework (drives flow)  │  specify → plan → tasks → implement → conform
│  Templates, gates, exit conds │
└──────────┬───────────────────┘
           │ domain knowledge
           ▼
┌──────────────────────────────┐
│  Agent Mesh Skill (domain)    │  agents, workflows, toolsets, HITL,
│  References + constitution    │  entrypoints, evals, deploy, testing
└──────────────────────────────┘
```

What transfers to the domain extension:
- All 12 reference files (patterns, gotchas, sam CLI)
- Constitution (universal Agent Mesh development rules)
- Config templates (env, broker MCP, docker-compose, EP MCP wrapper)

What the SDD framework provides (removed from skill):
- Doc templates (spec, plan, tasks structure)
- SDD workflow with human gates
- Exit conditions and conformance checking
- Git checkpoint management

## Part 7 — Roadmap recommendation

### Quick wins (one quarter)
- Restructure skill as domain extension for standard SDD frameworks
- Publish built-in skills as external agent-plugins
- Fix token invalidation (org-level session exclusivity)
- Add `apiBase` to model schema example
- Add HITL config isolation (per-agent, not per-toolset)

### Medium term (two quarters)
- Agent Mesh MCP server (list/create agents, trigger workflows, run evals)
- `sam validate` command (spec → implementation conformance)
- Fix STR sandbox for desktop (`execute_sql_query` binary)
- A2A proxy as declarative config kind

### Long term
- `spec.yaml` format + `sam scaffold`
- Conformance dashboard
- Production drift detection
