---
name: solace-agent-mesh-development
description: Build, test, and deploy Solace Agent Mesh agents, workflows, toolsets, and entrypoints. Drives the full SDD process from spec to eval.
triggers:
  - agent mesh
  - sam config
  - sam eval
  - sam task
  - sam toolset
  - workflow
  - toolset
  - entrypoint
  - HITL
  - human in the loop
  - approval
  - Agent Mesh
  - build an agent
  - build a workflow
  - new use case
  - event-driven
  - stock-out
  - shipment delay
allowed_tools: Read Grep Glob Bash Write Edit WebFetch
---

# Solace Agent Mesh Development Skill

You have access to Solace Agent Mesh development guidance grounded in real build experience.

**Read ONLY the reference file you need, when you need it.** Do not read all files upfront.

## SDD workflow with human gates

Read `references/sdd-workflow.md` for the full workflow diagram and gate definitions.
**You MUST stop at each human gate and ask for approval before proceeding.**

## Visualization rules

**Always use Mermaid charts** for all visualizations:
- Event Storming, architecture, workflow DAG, task dependencies, sequence diagrams
- Color: orange=events, blue=commands, yellow=actors, green=read models, red=hot spots
- Number flow lines to show sequence

## Dependency on built-in Agent Mesh skills

This skill is **standalone** — it does NOT depend on the built-in desktop app skills
(`sam-agent-design`, `sam-workflow-design`, etc.). The references include everything
needed to build correctly.

However, if the user is working in the Agent Mesh desktop app's AI builder (not
Claude Code), the built-in skills provide the full design guides. Our `agents.md`,
`workflows.md`, and `hitl.md` are addendums that cover gotchas the built-in skills miss.

## First: detect the project state

Before answering, check what exists:

1. **No `sdd/spec.md`?** → This is a new project. Start the SDD flow (see below).
2. **Has `sdd/spec.md` but no `mesh/` directory?** → Spec exists, needs implementation. Read `references/project-structure.md`.
3. **Has `mesh/manifest.yaml`?** → Implementation in progress. Route to the right reference.
4. **Has `mesh/experiments/`?** → Eval phase. Read `references/evals.md`.

## New project → Drive the SDD flow

When starting a new Agent Mesh project, drive these phases in order:

### Phase 0: Setup
Check prerequisites and scaffold the project from bundled templates:

1. Copy templates to the project root:
   - `templates/CLAUDE.md.template` → `CLAUDE.md` (edit: fill in scenario)
   - `templates/env.example` → `.env.example` and `.env` (edit: credentials)
   - `templates/broker-mcp-config.yaml` → `broker-mcp-config.yaml`
   - `templates/docker-compose.yml` → `docker-compose.yml`
   - `templates/ep-mcp.sh` → `scripts/ep-mcp.sh`
   - `references/constitution.md` → `.claude/skills/agent-mesh/references/constitution.md`

2. Help the user with one-time manual steps:
   - Solace Cloud account (browser: https://console.solace.cloud/login/new-account)
   - API tokens: ask the user to add them directly to `.env` (never paste tokens into chat):
     - `SOLACE_CLOUD_TOKEN` — Account → Token Management, full permissions
     - `SOLACE_EP_TOKEN` — same or separate token for Event Portal MCP
   - Agent Mesh desktop app: `curl -fsSL https://raw.githubusercontent.com/SolaceProducts/solace-agent-mesh/main/install/install.sh | sh`
   - Gemini API key in desktop app Models UI

3. Configure MCP servers for Claude Code (Broker MCP + EP MCP).

Read `references/project-structure.md` for the full config repo layout.

### Phase 1: Specify
Ask the user: **"Describe your use case in one paragraph — what event triggers what action?"**
Then generate `sdd/spec.md` with:
- Business problem → Desired outcome → Scenario
- Event Storming (Mermaid: events, commands, actors, read models)
- Data model → Events (boundary + internal, with schemas)
- Agents (trigger, command, input, output, tools)
- Success criteria (functional, agent-level, integration, governance, eval)

### Phase 2: Plan
Generate `sdd/plan.md`: map spec requirements to Solace capabilities.
Design decisions, architecture diagram, harness-vs-console tracker.

### Phase 3: Tasks
Generate `sdd/tasks.md`: dependency-ordered, exit criteria per task.

### Phase 4: Build
Drive implementation phase-by-phase:
- Event design via EP MCP
- Code from spec (simulators, consumers, seed data)
- Infrastructure via Broker MCP (queues, subscriptions)
- Agents + workflow + toolsets + entrypoint via `sam config apply`

### Phase 5: Test + Eval
- Testing pyramid: toolset validate → agent test → HITL test → E2E
- Eval: dataset + evaluator + experiment → `sam eval run`

## Routing — find the reference by your question

| Question | Read this reference | Built-in skill (desktop app) |
|----------|-------------------|------------------------------|
| What's the SDD process? Human gates? Workflow? | `references/sdd-workflow.md` | (none — unique) |
| How to structure a config repo? Manifest? | `references/project-structure.md` | `sam-concepts`, `sam-docs` |
| How to write an agent? Structured output gotchas? | `references/agents.md` (addendum) | `sam-agent-design` (full guide) |
| How to build a workflow? Deployment gotchas? | `references/workflows.md` (addendum) | `sam-workflow-design` (full guide) |
| How to create Python tools? STR sandbox? | `references/toolsets.md` | (none — unique) |
| How to configure HITL? Gotchas? | `references/hitl.md` (addendum) | `sam-agent-design` HIL section |
| Event mesh entrypoint? Event-driven trigger? | `references/entrypoints.md` | (none — unique) |
| Evals? Datasets? Evaluators? HITL workaround? | `references/evals.md` | (none — unique) |
| Deploy? sam config plan/apply? Cache? | `references/deploy.md` | `sam-build-apply` (tool) |
| Testing pyramid? Deterministic vs eval? | `references/testing.md` | `sam-test-harness` (tool) |
| sam CLI commands? Flags? | `references/sam-cli.md` | (none — unique) |

**Addendum** references cover real-world gotchas that the built-in skills don't document.

## Delegation

For topics outside Agent Mesh agent/workflow development:
- **Topic design** → use `solace-topic-best-practices` skill
- **Queue/subscription management** → use Broker MCP tools
- **Event/schema design** → use Event Portal MCP tools
- **Messaging app code (JCSMP/Python)** → use `solace-application-development` skill

## Invariants

1. All patterns verified against Solace Agent Mesh v2.588.1 (desktop app, Nov 2026)
2. Content sourced from real build experience (.claude/skills/agent-mesh/references/constitution.md)
3. When in doubt, verify against live docs: `WebFetch` from docs.solace.com
4. Never hardcode versions — check `sam --version` and `sam config schema show <kind>`
5. Always scaffold toolsets with `sam toolset init` — never write from scratch
6. Always declare `input_schema` on event-driven workflows
7. Always use `output_schema_override` on workflow agent nodes that produce structured data