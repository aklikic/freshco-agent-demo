# Build Your Own Agent Mesh Use Case

> Harness-driven development with Claude Code. You describe what you want,
> the harness builds it — grounded by the Agent Mesh skill and constitution.

## Prerequisites (one-time setup)

Before starting, you need a Solace Cloud account and the Agent Mesh desktop app.
Tell Claude Code:

```
"Help me set up Solace Agent Mesh for development. I need:
- Solace Cloud account (free trial)
- Agent Mesh desktop app
- Broker MCP and Event Portal MCP configured
- Gemini as LLM provider

Follow the setup steps in docs/sdd/constitution.md section 8."
```

The harness will walk you through the install, create the broker via REST API,
configure MCP servers, and verify everything works.

## Install the skill

Copy the Agent Mesh skill to your project so Claude Code has grounding:

```bash
cp -r .claude/skills/agent-mesh /path/to/your-project/.claude/skills/
```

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

```bash
NEW_PROJECT=/path/to/your-project

# Harness context (Claude Code reads this automatically)
cp docs/sdd/CLAUDE.md.template $NEW_PROJECT/CLAUDE.md
# → Edit: fill in your scenario, architecture, stack

# Universal Agent Mesh rules (copy as-is — not project-specific)
mkdir -p $NEW_PROJECT/docs/sdd
cp docs/sdd/constitution.md $NEW_PROJECT/docs/sdd/

# Skill (Claude Code grounding — copy as-is)
cp -r .claude/skills/agent-mesh $NEW_PROJECT/.claude/skills/

# Config templates
cp .env.example $NEW_PROJECT/
cp broker-mcp-config.yaml $NEW_PROJECT/
cp docker-compose.yml $NEW_PROJECT/
mkdir -p $NEW_PROJECT/scripts
cp scripts/ep-mcp.sh $NEW_PROJECT/scripts/

# Then:
cd $NEW_PROJECT
cp .env.example .env   # fill in your credentials
claude                  # start Claude Code — it reads CLAUDE.md automatically
```

### What each file does

| File | Type | Edit for your project? |
|------|------|----------------------|
| `CLAUDE.md` | Harness context — Claude Code reads it on every session | **Yes** — fill in your scenario |
| `docs/sdd/constitution.md` | Universal Agent Mesh development rules | **No** — copy as-is |
| `.claude/skills/agent-mesh/` | Skill with 10 reference files | **No** — copy as-is |
| `.env.example` | Env var template | **Yes** — your credentials |
| `broker-mcp-config.yaml` | Broker MCP config (uses env vars) | **No** — works via env vars |
| `docker-compose.yml` | Local broker fallback | **No** — copy as-is |
| `scripts/ep-mcp.sh` | EP MCP wrapper (sources .env) | **No** — copy as-is |
