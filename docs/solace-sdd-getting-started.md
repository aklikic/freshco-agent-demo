# Build Your Own Solace Use Case

> The skill drives the entire process. You describe your use case,
> the harness builds it — with human gates at every critical transition.
>
> For the methodology behind this process, see [sdd-methodology.md](sdd-methodology.md).

## Getting started

Copy the skill, start Claude Code, describe your problem:

```bash
cp -r .claude/skills/agent-mesh /path/to/your-project/.claude/skills/
cd /path/to/your-project
claude
```

```
"I want to build an event-driven agent solution for [your use case]."
```

The skill detects no `sdd/spec.md` → starts the SDD flow → scaffolds from templates → goes.

## The SDD flow

The skill drives 6 phases with **5 human gates** where the harness stops and asks for approval.

```
Phase 0: Setup
  → scaffold project from templates, install tools, configure MCP
  → verify: broker reachable, sam works, MCP servers respond

Phase 1: Specify
  → generate sdd/spec.md (Event Storming, events, agents, tools, criteria)
  🔒 GATE 1: "Does this spec match your use case?"

Phase 2: Plan
  → generate sdd/plan.md (architecture, decisions, gaps)
  🔒 GATE 2: "Does this plan look right?"

Phase 3: Tasks
  → generate sdd/tasks.md (phased, dependency-ordered, exit criteria)
  🔒 GATE 3: "Are the phases and priorities right?"

Phase 4: Build (per task phase)
  → event design (EP MCP), code, infrastructure
  🔒 GATE 4: "Approve these broker changes?" (before queue creation)
  → agents, workflow, toolsets, entrypoint (sam config apply)

Phase 5: Test + Eval
  → testing pyramid: toolset validate → agent test → HITL → E2E → sam eval
  🔒 GATE 5: "Eval shows X/Y pass. Accept?"
```

Each gate presents the work and asks for explicit approval before proceeding.

## What the harness does vs. what you do

| | Harness | You |
|---|---------|-----|
| Create Solace Cloud account | — | Browser (one-time) |
| Create API token | — | Browser (one-time) |
| Configure Gemini API key | — | Desktop app UI (one-time) |
| Everything else | Driven by skill | Review at gates |

## What the skill ships

One `cp -r` gives you everything:

| In the skill | Purpose |
|-------------|---------|
| `SKILL.md` | SDD flow driver + reference router |
| `references/` (13 files) | Agent Mesh patterns, constitution, sam CLI |
| `references/sdd-workflow.md` | Full workflow with 5 human gates |
| `templates/spec.md.template` | Spec structure (Event Storming, events, agents) |
| `templates/plan.md.template` | Plan structure (architecture, decisions, gaps) |
| `templates/tasks.md.template` | Tasks structure (phases, dependencies, exit criteria) |
| `templates/CLAUDE.md.template` | Harness context (fill in your scenario) |
| `templates/env.example` | Credentials template |
| `templates/broker-mcp-config.yaml` | Broker MCP config |
| `templates/docker-compose.yml` | Local broker fallback |
| `templates/ep-mcp.sh` | EP MCP wrapper |

## File convention

SDD-generated docs go in `sdd/` (lowercase filenames):
```
sdd/
├── spec.md       ← what to build
├── plan.md       ← how to build it
└── tasks.md      ← ordered work items
```

Everything else (project docs, build evidence, feedback) goes in `docs/` or root.
