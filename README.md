# FreshCo Stock-out Firefighter

> https://github.com/aklikic/freshco-agent-demo

Demo of event-driven, governed AI agents on Solace Platform + Agent Mesh, built with Claude Code.

## Quick start

```bash
git clone https://github.com/aklikic/freshco-agent-demo.git
cd freshco-agent-demo

# Copy and fill in your credentials
cp .env.example .env

# Option A: Solace Cloud broker (recommended for demo)
# → Create a free broker at https://console.solace.cloud

# Option B: Local broker (development fallback)
docker compose up -d
# Management UI: http://localhost:8080 (admin/admin)
```

Then open in Claude Code:
```bash
claude
# First prompt: "Read CLAUDE.md, then help me with Phase 0"
```

## Docs

| Doc | Purpose |
|-----|---------|
| `CLAUDE.md` | Project context and working rules |
| `docs/spec.md` | What we're building (technology-agnostic, 38 success criteria) |
| `docs/PLAN.md` | How we're building it (Solace architecture + decisions) |
| `docs/tasks.md` | Ordered tasks across 8 phases |
| `docs/demo-script.md` | DevEx and business demo scripts |
| `docs/constitution.md` | Development rules distilled from real build experience |
| `docs/setup-log.md` | Detailed build log with every command and DX finding |
| `docs/solace-notes.md` | Research summary + 15 interview questions with answers |
| `docs/ep-ids.md` | Event Portal resource IDs for reference |

## Build phases

Each phase creates a git branch as a demo checkpoint:

| Phase | Branch | What |
|-------|--------|------|
| 0 | `step-0-setup` | Broker, Agent Mesh, MCP servers, Gemini |
| 1 | `step-1-spec` | Event Portal: 7 events, 5 apps, AsyncAPI |
| 2 | `step-2-codegen` | Truck simulator, WMS consumer, seed data |
| 3 | `step-3-infra` | Queues via Broker MCP (fan-out, partitioned) |
| 4 | `step-4-agents` | Agents, workflow DAG, entrypoint, error handling |
| 5 | `step-5-evals` | Eval dataset, CI gate, Experiment Lab |
| 6 | `step-6-agent-mesh-skill` | Agent Mesh skill + SDD proposal |
| 7 | main | Rehearsal, recordings, fallback tests |

All company names in the scenario are fictional.
