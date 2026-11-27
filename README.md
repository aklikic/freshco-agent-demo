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

## The use case

| File | Purpose |
|------|---------|
| [sdd/spec.md](sdd/spec.md) | What we built — 7 events, 5 agents, 38 success criteria |
| [sdd/plan.md](sdd/plan.md) | How we built it — Solace architecture, 8 design decisions |
| [sdd/tasks.md](sdd/tasks.md) | Ordered tasks across 8 phases |
| [presentation/demo-script.md](presentation/demo-script.md) | Demo beats (conference 6min, DevEx 20min, business 10min) |
| [setup-log.md](setup-log.md) | Build evidence — every command, error, fix, DX finding |

---

## "I want to..."

### Build my own use case

```bash
cp -r .claude/skills/agent-mesh /path/to/your-project/.claude/skills/
```

| File | Purpose |
|------|---------|
| [.claude/skills/agent-mesh/](.claude/skills/agent-mesh/) | Standalone skill — 21 files, copy and go |
| [docs/solace-sdd-getting-started.md](docs/solace-sdd-getting-started.md) | How to get started |

### Understand the SDD process

| File | Purpose |
|------|---------|
| [docs/sdd-methodology.md](docs/sdd-methodology.md) | Why SDD, the process, standalone vs domain extension |

### Present at a conference

| File | Purpose |
|------|---------|
| [presentation/deck.md](presentation/deck.md) | 11-slide deck — speed, control, resilience, day 2, democratize |
| [presentation/demo-script.md](presentation/demo-script.md) | Demo beats aligned with deck slides |

### Give feedback to Solace

| File | Purpose |
|------|---------|
| [docs/solace-dx-feedback.md](docs/solace-dx-feedback.md) | 14 friction points with workarounds and suggestions |

---

## Architecture

```mermaid
flowchart TD
    subgraph Ingress
        SIM[Truck Simulator<br/>MQTT]
    end

    subgraph Broker["Solace Cloud Broker"]
        Q1[q.storeops.delays]
        Q2[q.analytics.delays]
        Q3[q.audit.all]
        Q4[q.wms.transfers<br/>partitioned, DMQ, TTL]
    end

    subgraph AM["Solace Agent Mesh"]
        EP[Event Mesh<br/>Entrypoint]
        IA[ImpactAgent<br/>at-risk SKUs]
        DN{Severity?}
        RA[ReplenishmentAgent<br/>propose transfer]
        AA[ApprovalAgent<br/>HITL approval]
        PUB[Publish<br/>TransferRequested]
    end

    subgraph Consumers
        WMS[WMS Consumer<br/>idempotent]
    end

    SIM -->|1. event| Q1
    SIM -.-> Q2
    SIM -.-> Q3
    Q1 -->|2.| EP
    EP -->|3.| IA
    IA -->|4.| DN
    DN -->|high| RA
    RA -->|5.| AA
    AA -->|6. approved| PUB
    PUB -->|7.| Q4
    Q4 -->|8.| WMS

    style SIM fill:#3498db,color:#fff
    style AA fill:#f39c12,color:#fff
    style WMS fill:#27ae60,color:#fff
    style Q4 fill:#e74c3c,color:#fff
```

## Implementation

| Directory | What's in it |
|-----------|-------------|
| `mesh/` | Agent Mesh declarative config — the core of the solution |
| `mesh/agents/` | 4 agents: impact-agent, replenishment-agent, approval-agent, approval-agent-eval |
| `mesh/workflows/` | 2 workflows: stockout-firefighter (production), stockout-firefighter-eval (eval-safe) |
| `mesh/toolsets/` | 2 toolsets: inventory-tools (4 tools), transfer-tools (4 tools) — Python, sam-tool-sdk |
| `mesh/entrypoints/` | Event mesh entrypoint connecting Solace Cloud broker to workflow |
| `mesh/models/` | Gemini 2.5 Pro model config |
| `mesh/datasets/` | 5 eval test cases (high, medium, low severity paths) |
| `mesh/evaluators/` | LLM judge evaluator for workflow output quality |
| `mesh/experiments/` | Regression experiment targeting eval workflow |
| `simulator/` | Truck delay simulator — publishes ShipmentDelayed over MQTT |
| `wms/` | WMS consumer — subscribes to TransferRequested, deduplicates, publishes TransferCompleted |
| `data/` | SQLite seed data generator (reference — tools use stubbed data) |
| `infra/` | Queue creation script via SEMP API |
| `scripts/` | Utility scripts: EP MCP wrapper, AsyncAPI generator, verification scripts |
| `specs/` | AsyncAPI specs (5 apps) + JSON schemas (5 events) |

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
