# FreshCo Stock-out Firefighter

> https://github.com/aklikic/freshco-agent-demo

**Reference implementation** of event-driven, governed AI agents on the Solace platform,
built with Claude Code using harness-driven spec-driven development.

A delivery truck to store 042 is 3 hours late. Agents detect which products will run out,
propose a store-to-store transfer, route it through human approval, and execute — all
triggered by an event, in under 60 seconds.

### Key outcomes

- **Speed** — from business problem to working governed agents in hours, harness drives ~90%
- **Control** — 38 success criteria, eval gate (5/5 pass), regression blocking
- **Resilience** — HITL, partitioned queues, DMQ, retry chains, audit — governed from day 1
- **Production-ready** — same config locally and on Solace Cloud, multi-region HA, zero re-architecture

---

## This repo contains

### 1. Reference Implementation

A complete, working Agent Mesh solution you can run and study.

| File | Purpose |
|------|---------|
| [sdd/spec.md](sdd/spec.md) | What we built — 7 events, 5 agents, 38 success criteria |
| [sdd/plan.md](sdd/plan.md) | How we built it — Solace architecture, 8 design decisions |
| [sdd/tasks.md](sdd/tasks.md) | Ordered tasks across 8 phases |
| [setup-log.md](setup-log.md) | Build evidence — every command, error, fix, DX finding |

### 2. Reusable Skill + SDD Process

Copy the skill to any project and start building your own Solace solution.

| File | Purpose |
|------|---------|
| [.claude/skills/agent-mesh/](.claude/skills/agent-mesh/) | Standalone skill — 21 files (references, constitution, templates, SDD workflow) |
| [docs/solace-sdd-getting-started.md](docs/solace-sdd-getting-started.md) | How to use the skill |
| [docs/sdd-methodology.md](docs/sdd-methodology.md) | Why SDD, the process, standalone vs domain extension |

```bash
cp -r .claude/skills/agent-mesh /path/to/your-project/.claude/skills/
```

### 3. Presentation + Feedback

| File | Purpose |
|------|---------|
| [presentation/deck.md](presentation/deck.md) | 11-slide deck — speed, control, resilience, day 2, democratize |
| [presentation/demo-script.md](presentation/demo-script.md) | Demo beats for 3 modes (conference 6min, DevEx 20min, business 10min) |
| [docs/solace-dx-feedback.md](docs/solace-dx-feedback.md) | DX gap analysis — 14 friction points with workarounds and suggestions |

---

## Architecture

```
Truck simulator → MQTT → Solace Cloud broker → q.storeops.delays
  → Event mesh entrypoint → Agent Mesh workflow:
    1. ImpactAgent (severity: high) → 2. Switch
    3. ReplenishmentAgent (store 017, €44) → 4. ApprovalAgent (HITL)
    5. Publish TransferRequested → q.wms.transfers → WMS consumer
```

## Build phases

| Phase | Branch | What |
|-------|--------|------|
| 0 | `step-0-setup` | Broker, Agent Mesh, MCP servers, Gemini |
| 1 | `step-1-spec` | Event Portal: 7 events, 5 apps, AsyncAPI |
| 2 | `step-2-codegen` | Truck simulator, WMS consumer, seed data |
| 3 | `step-3-infra` | Queues via Broker MCP (fan-out, partitioned) |
| 4 | `step-4-agents` | Agents, workflow, entrypoint, HITL, error handling |
| 5 | `step-5-evals` | Eval: 5/5 pass, 100% excellent |
| 6 | `step-6-agent-mesh-skill` | Skill + DX feedback |

All company names in the scenario are fictional.
