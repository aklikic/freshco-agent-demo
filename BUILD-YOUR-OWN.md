# Build Your Own Agent Mesh Use Case

> Harness-driven development with Claude Code. You describe what you want,
> the harness builds it — grounded by the Agent Mesh skill and constitution.

## Getting started

The only prerequisite is the **Agent Mesh skill**. It ships with everything
you need: reference docs, constitution, templates, config files.

```bash
# Copy the skill to your new project
cp -r .claude/skills/agent-mesh /path/to/your-project/.claude/skills/

# Start Claude Code
cd /path/to/your-project
claude
```

Then tell Claude Code:

```
"I want to build an event-driven agent solution for [your use case].
Set up the project."
```

The skill detects there's no `docs/spec.md` → starts the SDD flow automatically.
It scaffolds the project from bundled templates, walks you through the one-time
manual steps (Solace Cloud account, API key), and starts the spec.

## The harness-driven SDD flow

### Step 1: Specify

Tell the harness your use case in natural language:

```
"I want to build an event-driven agent solution for [describe your problem].

Here's the scenario: [concrete example with fictional data].

Create a spec.md following the Event Storming pattern from the FreshCo demo:
business problem → desired outcome → scenario → event storming → data model →
events (boundary + internal) → agents with tools → success criteria."
```

The harness creates `docs/spec.md` with events, agents, tools, and success criteria.

### Step 2: Plan

```
"Now create PLAN.md. Choose Solace capabilities for each spec requirement.
Document design decisions. Include the self-contained demo strategy
and harness-vs-console gap tracker."
```

### Step 3: Tasks

```
"Generate tasks.md from the plan. Dependency-ordered, with exit criteria
per task. Follow the phase structure: setup → event design → code →
infrastructure → agents → evals → rehearsal."
```

### Step 4: Build (phase by phase)

For each phase, tell the harness:

```
"Start Phase 0 — set up the development environment."
"Start Phase 1 — design events in Event Portal via EP MCP."
"Start Phase 3 — create queues via Broker MCP."
"Start Phase 4 — build agents, workflow, and entrypoint."
```

The harness uses:
- **Broker MCP** to create queues and subscriptions
- **Event Portal MCP** to design events and schemas
- **`sam` CLI** (via Bash) to scaffold toolsets, deploy config, run tests
- **The skill references** to generate correct YAML on the first try

### Step 5: Test

```
"Run the testing pyramid:
1. Validate toolsets: sam toolset validate
2. Test each agent individually: sam task send --agent <name>
3. Test HITL approve and deny paths
4. Run the full workflow via orchestrator
5. Fire an event through the entrypoint for E2E test"
```

### Step 6: Evaluate

```
"Create an eval dataset with test cases covering all severity paths
and boundary conditions. Create an LLM judge evaluator. Run sam eval."
```

### Step 7: Iterate

```
"The eval shows 4/5 pass. SHP-HIGH-003 scored poor. Debug it."
```

The harness checks stub data completeness, prompt quality, and tool parameter types.

---

## What the harness does vs. what you do manually

| Step | Harness (Claude Code) | Manual (you) |
|------|----------------------|-------------|
| Create Solace Cloud account | — | Browser (one-time) |
| Create API token | — | Browser (one-time) |
| Install Agent Mesh desktop app | Runs `curl \| sh` | — |
| Create broker service | REST API call | — |
| Configure MCP servers | Edits `.mcp.json` | — |
| Design events in Event Portal | EP MCP tools | Verify in EP console |
| Create queues | Broker MCP tools | Verify in Broker console |
| Write agent/workflow YAML | Generates from spec + skill grounding | — |
| Scaffold toolsets | `sam toolset init` via Bash | — |
| Write tool code | Generates Python with `sam-tool-sdk` | — |
| Deploy | `sam config apply` via Bash | — |
| Test agents | `sam task send` via Bash | — |
| Test HITL | `--hil-auto-approve` / `--hil-deny` via Bash | Click approve/deny in desktop app (demo) |
| Run evals | `sam eval run` via Bash | View results in Experiment Lab |
| Configure Gemini API key | — | Desktop app Models UI (one-time) |

**~90% harness-driven. Manual steps are one-time setup or visual verification.**

---

## Key prompts for the harness

| When you want to... | Tell Claude Code... |
|---------------------|---------------------|
| Start a new use case | "Create spec.md for [my scenario] using Event Storming" |
| Design events | "Create these events in Event Portal via EP MCP" |
| Create queues | "Create a partitioned queue for [topic] via Broker MCP" |
| Build an agent | "Create an agent that [behavior]. Follow the constitution patterns." |
| Build a workflow | "Wire the agents into a workflow DAG with switch routing" |
| Add HITL | "Add HITL approval on the [tool] tool for [agent]" |
| Connect to broker | "Create an event mesh entrypoint for [queue]" |
| Test an agent | "Test [agent] with this input: [data]" |
| Run evals | "Create eval dataset + evaluator + experiment, then run it" |
| Debug a failure | "The workflow failed at [node]. Check the logs and fix it." |
| Check test coverage | "Which success criteria are verified? Which are missing?" |

---

## What to copy for a new project

Just the skill — it includes everything:

```bash
cp -r .claude/skills/agent-mesh /path/to/your-project/.claude/skills/
```

The skill bundles:

| Bundled in skill | Purpose | Scaffolded by harness to... |
|-----------------|---------|---------------------------|
| `references/` (10 files) | Agent Mesh development patterns | — (stays in skill) |
| `references/constitution.md` | Universal development rules | `docs/sdd/constitution.md` |
| `templates/CLAUDE.md.template` | Harness context template | `CLAUDE.md` (edited with your scenario) |
| `templates/env.example` | Env var template | `.env.example` and `.env` |
| `templates/broker-mcp-config.yaml` | Broker MCP config | `broker-mcp-config.yaml` |
| `templates/docker-compose.yml` | Local broker fallback | `docker-compose.yml` |
| `templates/ep-mcp.sh` | EP MCP wrapper | `scripts/ep-mcp.sh` |

The harness copies these templates when you start Phase 0. You only edit
`CLAUDE.md` (your scenario) and `.env` (your credentials).
