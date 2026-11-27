# Build Your Own Agent Mesh Use Case

> Step-by-step guide for building a new event-driven AI agent solution
> using the SDD process we developed. Uses Claude Code as the harness.

## Prerequisites

### Accounts
- [ ] **Solace Cloud account** — [sign up free](https://console.solace.cloud/login/new-account) (30-day trial)
- [ ] **Gemini API key** — or any LLM provider supported by Agent Mesh

### Install
```bash
# 1. Agent Mesh desktop app (includes sam CLI + embedded broker)
curl -fsSL https://raw.githubusercontent.com/SolaceProducts/solace-agent-mesh/main/install/install.sh | sh

# 2. Add sam to your PATH
alias sam='"/Applications/Solace Agent Mesh.app/Contents/MacOS/sam-desktop"'

# 3. Broker MCP server (requires Go)
go install github.com/SolaceProducts/solace-broker-mcp/cmd/server@latest

# 4. Event Portal MCP server (requires uv)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 5. Python dependencies
pip install paho-mqtt python-dotenv pyyaml
```

### Configure Claude Code
```bash
# Add Broker MCP (start the server separately)
claude mcp add solace-broker --transport http http://localhost:9090/mcp -s project

# Add Event Portal MCP (uses wrapper script)
# See scripts/ep-mcp.sh for the pattern — sources .env for token
```

### Copy the Agent Mesh skill to your project
```bash
# From this repo, copy the skill to your project
cp -r .claude/skills/agent-mesh /path/to/your-project/.claude/skills/

# Claude Code will now load the skill automatically for Agent Mesh topics
```

---

## The SDD Process (step by step)

### Step 1: Write your spec (`docs/spec.md`)

Start with the business problem, not the architecture.

```markdown
# Feature Specification — [Your Use Case]

## 1. Business problem
What pain does this solve? Who feels it?

## 2. Desired outcome
What should the system do? (numbered list)

## 3. Scenario
Concrete example with fictional company + data.

## 4. Event Storming
Discover domain events, commands, actors, read models.
Use Mermaid: orange=events, blue=commands, yellow=actors, green=read models.

## 5. Data model
Tables/fields the agents will query.

## 6. Events
All events with JSON schemas and topic patterns.
Mark boundary (needs broker topic) vs workflow-internal.

## 7. Agents
For each agent: trigger event, command, input, output, tools.
List tools with what they read/write.

## 8. Success criteria
Functional + governance + evaluation criteria with how to verify each.
```

### Step 2: Create the implementation plan (`docs/PLAN.md`)

Map spec requirements to Solace capabilities. Document design decisions.

### Step 3: Generate tasks (`docs/tasks.md`)

Break the plan into dependency-ordered tasks with exit criteria.

### Step 4: Set up infrastructure

```bash
# Create Solace Cloud broker (via REST API)
source .env
curl -s -X POST -H "Authorization: Bearer $SOLACE_CLOUD_TOKEN" \
  -H "Content-Type: application/json" \
  "https://api.solace.cloud/api/v0/services" \
  -d '{"name":"my-demo","serviceTypeId":"developer","serviceClassId":"developer","datacenterId":"aks-westeurope","adminState":"start"}'

# Create queues via Broker MCP (from Claude Code)
# → Claude Code uses the Broker MCP to create queues, subscriptions

# Design events via Event Portal MCP (from Claude Code)
# → Claude Code uses the EP MCP to create domains, events, schemas
```

### Step 5: Build the Agent Mesh config

Follow the constitution (`docs/sdd/constitution.md`) for all patterns.

```bash
# Scaffold your config repo
mkdir -p mesh/{agents,workflows,models,entrypoints}

# Scaffold toolsets (ALWAYS use this, never write from scratch)
sam toolset init my-tools --lang python mesh

# Write agents, workflows, entrypoints as YAML
# The skill references guide you on the correct format

# Deploy
cd mesh && sam config apply
```

### Step 6: Test

Follow the testing pyramid:
```
1. sam toolset validate <name>              # tool schema check
2. sam task send --agent <name> "prompt"    # agent unit test
3. sam task send --hil-auto-approve ...     # HITL test
4. sam task send "Run my-workflow..."       # workflow via orchestrator
5. python3 simulator/my_event.py           # E2E via event entrypoint
6. sam eval run my-experiment --url ...     # eval quality check
```

### Step 7: Evaluate

```bash
# Create dataset, evaluator, experiment in mesh/
# See mesh/datasets/, mesh/evaluators/, mesh/experiments/ for examples

sam eval run my-regression --insecure --url http://localhost:8800
```

---

## Key rules (from the constitution)

1. **Toolsets:** always scaffold with `sam toolset init`. Never write from scratch.
2. **Structured output:** use `output_schema_override` on **workflow nodes**, not agent YAML.
3. **input_schema:** required on workflows triggered by event mesh entrypoints.
4. **Tool names:** prefixed as `<toolset>__<tool>` in workflows.
5. **HITL:** only works with interactive sessions (desktop chat, CLI). Not via entrypoints.
6. **STR sandbox:** no host filesystem or network access. Stub data or use connectors.
7. **Deploy sequence:** models → toolsets (wait for discovery) → agents → workflows → entrypoints.
8. **Cache:** clear `~/Library/Application Support/sam/.../toolsets/<name>` + `dist/` when source changes.

---

## Common pitfalls

| Pitfall | Symptom | Fix |
|---------|---------|-----|
| `tools:` at `spec:` level | Tools not available to workflow | Move to `spec.appConfig.tools:` |
| Missing `input_schema` | `workflow.input.storeId` is undefined | Add `input_schema` matching your event payload |
| `str` type annotation | "expected string, got object" | Change to `dict` if workflow passes objects |
| Stale STR cache | Old tool code runs despite changes | Clear STR cache + dist/ directory |
| HITL in entrypoint workflow | Tool executes without approval | Use desktop chat or CLI for HITL demo |
| Incomplete stub data | Agent says "safe" for at-risk items | Ensure ALL test case SKUs have matching stub data |
| Manifest `variables:` override | Can't toggle with env var | Don't put toggleable values in manifest |

---

## File structure to copy

```
your-project/
├── .claude/skills/agent-mesh/     # copy from this repo
├── .env.example                   # copy and adapt
├── CLAUDE.md                      # your project context
├── docs/
│   ├── spec.md                    # your spec
│   ├── PLAN.md                    # your plan
│   └── tasks.md                   # your tasks
├── mesh/                          # your Agent Mesh config
│   ├── manifest.yaml
│   ├── models/
│   ├── agents/
│   ├── workflows/
│   ├── toolsets/
│   ├── entrypoints/
│   ├── datasets/
│   ├── evaluators/
│   └── experiments/
├── scripts/
│   └── ep-mcp.sh                 # copy and adapt
├── broker-mcp-config.yaml        # copy and adapt
└── docker-compose.yml             # copy (local broker fallback)
```
