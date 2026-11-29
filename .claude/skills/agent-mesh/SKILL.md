---
name: solace-agent-mesh-development
description: Build, test, and deploy Solace Agent Mesh agents, workflows, toolsets, and entrypoints. Drives the full SDD process from spec to eval.
triggers:
  - solace agent mesh
  - solace agent
  - sam config apply
  - sam config plan
  - sam eval run
  - sam task send
  - sam toolset init
  - agent mesh workflow
  - agent mesh toolset
  - agent mesh entrypoint
  - solace HITL
  - solace event-driven
  - solace use case
allowed_tools: Read Grep Glob Bash Write Edit WebFetch
---

# Solace Agent Mesh Development Skill

You have access to Solace Agent Mesh development guidance grounded in real build experience.

**Read ONLY the reference file you need, when you need it.** Do not read all files upfront.

## SDD workflow with human gates

Read `references/sdd-workflow.md` for the full workflow diagram and gate definitions.

**Non-negotiable rules:**
- **Stop at every human gate** and ask for approval before proceeding.
- **Never defer, skip, or deprioritize** a task, criterion, or phase without explicit human approval at a gate.
- **Never mark something as "done later"** — if it can't be done now, stop and ask.
- If you encounter a blocker, **stop and explain** — don't silently work around it.
- **If a task takes more than 2-3 attempts or requires a non-obvious workaround, trigger an ad-hoc gate.** Present: what you tried, why it failed, and 2-3 options to proceed. The human picks the path.
- The human decides what to defer, not the harness.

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

Before answering, check what exists to determine where to resume:

1. **No `sdd/spec.md`?** → New project. Start the SDD flow from Phase 0.
2. **Has `sdd/spec.md` but no `sdd/plan.md`?** → Spec done, start Phase 2 (Plan).
3. **Has `sdd/plan.md` but no `sdd/tasks.md`?** → Plan done, start Phase 3 (Tasks).
4. **Has `sdd/tasks.md` but no `mesh/` directory?** → Tasks done, start Phase 4 (Build). Read `references/project-structure.md`.
5. **Has `mesh/manifest.yaml`?** → Implementation in progress. Read `sdd/tasks.md` and check the traceability matrix for the first task with status not `done`. Resume from that task.
6. **Has `mesh/experiments/`?** → Eval phase. Read `references/evals.md`.

**Resuming mid-phase:** If `sdd/tasks.md` has a traceability matrix, read it to find
where work stopped. Look for tasks marked `done` vs unmarked. If git is available, check
git log for recent commits to understand what was last completed. Present your assessment to the
user: "It looks like Phase 4 is in progress — tasks T1-T3 are done, T4 is next. Continue?"

## New project → Drive the SDD flow

When starting a new Agent Mesh project, drive these phases in order:

### Phase 0: Setup

**First, check the harness model.** This skill was built and tested with **Claude Opus**.
If the user is running a different model (Sonnet, Haiku, or non-Claude), warn them:
"This skill was tested with Claude Opus. Other models may produce lower quality specs,
miss edge cases, or struggle with complex reasoning steps. Proceed, but review outputs
more carefully at each gate."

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
   - **Ask the user:** "Which LLM provider? (Gemini, OpenAI, Anthropic, AWS Bedrock, Azure OpenAI)" — configure API key in desktop app Models UI

3. Configure MCP servers for Claude Code (Broker MCP + EP MCP).

Read `references/project-structure.md` for the full config repo layout.

### Phase 1: Specify
Ask the user to provide (or answer questions about) the following **spec inputs**:

| Input | Question | Why it matters |
|-------|----------|---------------|
| **Trigger event** | What event starts the process? (e.g. "truck delayed", "order placed", "sensor alert") | Defines the entrypoint and first topic |
| **Business problem** | What pain does this solve? Who feels it? What's the cost of inaction? | Frames the scenario and success criteria |
| **Decision logic** | What does the system need to figure out? What data drives the decision? | Defines agents, tools, and read models |
| **Action** | What action does it propose? (e.g. "transfer stock", "cancel order", "dispatch crew") | Defines the output event and downstream command |
| **Approval** | Does a human need to approve? Who? Are there value/role thresholds? | Determines HITL config and approval-router logic |
| **Downstream systems** | What system executes the action? (e.g. WMS, ERP, ticketing) | Defines consumers and output queues |
| **Data sources** | Where does the decision data live? (DB, API, static rules) | Determines tool implementation (real vs stubbed) |
| **Severity / routing** | Are there different paths based on severity or type? | Defines workflow switch nodes |
| **Resilience** | What happens on failure? Retry? Dead-letter? Timeout? | Defines queue config and error handling |
| **Governance** | What governance do you need? Options: HITL approval, audit trail, RBAC, token budgets, eval gates. Not all are required — pick what fits. | Only include what the use case needs |

The user can provide this as a paragraph, a list, or answer iteratively. If information is
missing, ask clarifying questions before generating the spec. Don't assume — ask.

Then generate `sdd/spec.md` using `templates/spec.md.template`. The spec is **technology-agnostic** — what to build, not how. Enforce:

- Business problem → Desired outcome → Scenario
- Event Storming (Mermaid: events, commands, actors, read models)
- Data model → Events (boundary + internal, with schemas + **concrete example payloads**)
- Agents — **one agent = one decision**. Split if an agent does two things.
- Structured output per agent — the JSON contract each agent returns
- Approval thresholds — explicit and testable, not vague
- All data sources listed with expected schemas
- All severity / routing paths defined (each needs its own test)
- Resilience requirements (crash, duplicate, timeout — testable, not afterthoughts)
- **Success criteria with test mapping** — every criterion must specify:
  - **Test type**: which level of the testing pyramid verifies it
  - **Test method**: the exact command or script
  - **Passing condition**: what "pass" looks like
- If a criterion can't be mapped to a test, rewrite it until it can

🔒 **GATE 1: Stop.** Present the spec to the user. Ask: "Does this spec match your use case?
Any events, agents, or criteria to add/change?" Do NOT proceed to the plan without approval.

### Phase 2: Plan
Generate `sdd/plan.md` by **systematically deriving from the spec**. The plan is **Solace-specific** — how to build it.

**First, ask the user:** "Is this a self-contained prototype/demo or a production system?"
This drives key decisions:

| | Prototype / Demo | Production |
|---|-----------------|------------|
| **Data** | Stubbed only | Real DB/API + stubbed for local testing |
| **HITL** | Desktop app, CLI testing | Slack/Teams/custom entrypoint + desktop for testing |
| **Broker** | Local Docker or cloud free tier | Cloud multi-region HA + local for testing |
| **Error handling** | Basic retry + on_exit | Full retry + DMQ + alerting + monitoring |
| **Evals** | Offline dataset covering demo scenarios | Offline + online, bad cases feed back |

**Both need a self-contained local testing setup.** Even production builds use stubbed data
and a local broker for development and testing. The difference is what gets deployed —
prototype stops at local, production adds real integrations, cloud infra, and online evals.

Document the choice as a design decision (D1) in the plan.

**Derivation rules — walk the spec, map each element:**

| Spec element | Plan output |
|-------------|-------------|
| Each **boundary event** | → topic name (using taxonomy convention), queue, subscription, AsyncAPI channel |
| **All spec events combined** | → AsyncAPI spec with channels, schemas, protocol bindings (Solace-specific) |
| Each **fan-out consumer** in Event Storming | → additional queue with subscription to same topic |
| Each **agent** | → agent YAML config, model assignment, toolset reference |
| Each agent's **tools** | → toolset implementation (real vs stubbed, based on STR constraints) |
| Each agent's **structured output** | → `output_schema_override` on the workflow node (not agent YAML) |
| Each **routing path** (severity/type) | → workflow switch node with conditions |
| Each **approval rule** | → HITL config: per-toolset scoping, threshold logic in custom tool |
| Each **resilience requirement** | → queue config (partitioned, DMQ, TTL, retry) |
| Each **downstream system** | → consumer implementation, output queue |

**AsyncAPI generation:**
The plan should generate AsyncAPI specs from the spec's event definitions. The spec has
simple JSON examples (human-readable); the plan adds Solace-specific detail:
- Channels with topic taxonomy naming
- JSON Schema from spec example payloads
- Solace protocol bindings (MQTT, SMF)
- Application definitions (publishers, subscribers)
These AsyncAPI specs are pushed to Event Portal (via EP MCP) during the Build phase.

**Additional plan sections:**
- Architecture diagram (Mermaid) — derived from Event Storming + queues
- Design decisions (Dn) — document each trade-off with rationale
- Topic taxonomy convention — define once, drives all topic names
- HITL scope and limitations — entrypoint sessions, eval workarounds
- Harness-vs-console tracker — what's automated vs manual
- Gaps identified — anything the spec requires that Solace can't do (yet)

**Checkpoint:** every spec element should appear in the plan. If something from the spec
has no plan mapping, either the spec has unnecessary detail or the plan is incomplete.

🔒 **GATE 2: Stop.** Present the plan to the user. Ask: "Does this plan look right?
Any design decisions to change?" Do NOT proceed to tasks without approval.

### Phase 3: Tasks
Generate `sdd/tasks.md`: dependency-ordered, exit criteria per task.
**Every success criterion from the spec must have a task that implements its test.**
Generate a traceability matrix (criterion → task → test command → status) in the spec.

🔒 **GATE 3: Stop.** Present the tasks to the user. Ask: "Are the phases and priorities right?
Ready to start building?" Do NOT proceed to implementation without approval.

### Phase 4: Build
Drive implementation phase-by-phase:
- Event design via EP MCP
- Code from spec (simulators, consumers, seed data)
- 🔒 **GATE 4:** Before creating/modifying broker queues — present changes, get approval
- Infrastructure via Broker MCP (queues, subscriptions)
- Agents + workflow + toolsets + entrypoint via `sam config apply`

### Phase 5: Test + Eval
- Testing pyramid: toolset validate → agent test → HITL test → E2E
- Eval: dataset + evaluator + experiment → `sam eval run`
- 🔒 **GATE 5:** Present eval results. "X/Y pass. Accept, or fix and re-run?"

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