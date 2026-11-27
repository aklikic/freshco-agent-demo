# FreshCo Stock-out Firefighter

> https://github.com/aklikic/freshco-agent-demo

**Reference implementation** of event-driven, governed AI agents on Solace Platform +
Agent Mesh, built with Claude Code using harness-driven spec-driven development.

A delivery truck to store 042 is 3 hours late. Agents detect which products will run out,
propose a store-to-store transfer, route it through human approval, and execute — all
triggered by an event, in under 60 seconds.

## This repo contains three things

### 1. Reference Implementation

The FreshCo demo — a complete, working Agent Mesh solution you can run and study.

| Doc | Purpose |
|-----|---------|
| [spec.md](docs/spec.md) | What we built — 7 events, 5 agents, 38 success criteria |
| [PLAN.md](docs/PLAN.md) | How we built it — Solace architecture, 8 design decisions |
| [tasks.md](docs/tasks.md) | Ordered tasks across 8 phases |
| [demo-script.md](docs/demo-script.md) | DevEx (20 min) and business (10 min) demo scripts |
| [setup-log.md](docs/setup-log.md) | Detailed build log — every command, error, fix, DX finding |

### 2. Reusable Skill

The Agent Mesh development skill — copy it to any project and start building.

| What | Where |
|------|-------|
| Skill (21 files) | [.claude/skills/agent-mesh/](.claude/skills/agent-mesh/) |
| How to use it | [BUILD-YOUR-OWN.md](docs/BUILD-YOUR-OWN.md) |

```bash
# Start a new project — just copy the skill
cp -r .claude/skills/agent-mesh /path/to/your-project/.claude/skills/
```

The skill includes: 13 reference files, constitution, SDD workflow with human gates,
doc templates, and config templates. It's standalone — drives the full SDD process.

### 3. Feedback for Solace

Concrete product feedback grounded in real build experience.

| Doc | Purpose |
|-----|---------|
| [solace-sdd-proposal.md](docs/solace-sdd-proposal.md) | DX gap analysis, 14 friction points with workarounds, skill architecture, competitive positioning, roadmap |

---

## Quick start

```bash
git clone https://github.com/aklikic/freshco-agent-demo.git
cd freshco-agent-demo
cp .env.example .env              # fill in credentials
```

## Architecture

```
Truck simulator → MQTT → Solace Cloud broker → q.storeops.delays
  → Event mesh entrypoint → Agent Mesh workflow:
    1. ImpactAgent (severity: high) → 2. Switch
    3. ReplenishmentAgent (store 017, €44) → 4. ApprovalAgent (HITL)
    5. Publish TransferRequested → q.wms.transfers → WMS consumer
```

## Key results

- Full E2E event-driven flow: simulator → broker → entrypoint → workflow → result (~40s)
- HITL approval: wired + tested (approve/deny via CLI and desktop app)
- Eval: 5/5 pass, 100% excellent
- 38 success criteria defined, majority verified

## Build phases

| Phase | Branch | What |
|-------|--------|------|
| 0 | `step-0-setup` | Broker, Agent Mesh, MCP servers, Gemini |
| 1 | `step-1-spec` | Event Portal: 7 events, 5 apps, AsyncAPI |
| 2 | `step-2-codegen` | Truck simulator, WMS consumer, seed data |
| 3 | `step-3-infra` | Queues via Broker MCP (fan-out, partitioned) |
| 4 | `step-4-agents` | Agents, workflow, entrypoint, HITL, error handling |
| 5 | `step-5-evals` | Eval: 5/5 pass, 100% excellent |
| 6 | `step-6-agent-mesh-skill` | Skill + SDD proposal |

All company names in the scenario are fictional.
