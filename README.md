# FreshCo Stock-out Firefighter

> https://github.com/aklikic/freshco-agent-demo

Event-driven, governed AI agents on Solace Platform + Agent Mesh, built with Claude Code
using harness-driven development.

A delivery truck to store 042 is 3 hours late. Agents detect which products will run out,
propose a store-to-store transfer, route it through human approval, and execute — all
triggered by an event, in under 60 seconds.

---

## 1. The Use Case

Everything needed to run the FreshCo demo.

| Doc | Purpose |
|-----|---------|
| [spec.md](docs/use-case/spec.md) | What we built — 7 events, 5 agents, 38 success criteria |
| [PLAN.md](docs/use-case/PLAN.md) | How we built it — Solace architecture, 8 design decisions |
| [tasks.md](docs/use-case/tasks.md) | Ordered tasks across 8 phases |
| [demo-script.md](docs/use-case/demo-script.md) | DevEx (20 min) and business (10 min) demo scripts |
| [solace-notes.md](docs/use-case/solace-notes.md) | 15 interview questions with detailed answers |

### Quick start
```bash
git clone https://github.com/aklikic/freshco-agent-demo.git
cd freshco-agent-demo
cp .env.example .env              # fill in credentials
docker compose up -d              # local broker (optional)
```

### Architecture
```
Truck simulator → MQTT → Solace Cloud broker → q.storeops.delays
  → Event mesh entrypoint → Agent Mesh workflow:
    1. ImpactAgent (severity: high) → 2. Switch
    3. ReplenishmentAgent (store 017, €44) → 4. ApprovalAgent (HITL)
    5. Publish TransferRequested → q.wms.transfers → WMS consumer
```

### Key results
- Full E2E event-driven flow: simulator → broker → entrypoint → workflow → result (~40s)
- HITL approval: wired + tested (approve/deny via CLI and desktop app)
- Eval: 5/5 pass, 100% excellent
- 38 success criteria defined, majority verified

---

## 2. The SDD Process

The spec-driven development process and patterns we used. **Use this as a template
for building other Agent Mesh use cases.**

| Doc | Purpose |
|-----|---------|
| [constitution.md](docs/sdd/constitution.md) | Development rules distilled from every failure — 8 sections covering project structure, agents, workflows, toolsets, HITL, entrypoints, testing, deploy |
| [setup-log.md](docs/sdd/setup-log.md) | Detailed Phase 0-5 build log — every command, error, fix, and DX finding |

### Agent Mesh Skill for Claude Code
The `.claude/skills/agent-mesh/` directory contains a working skill with 10 reference
files. Install it in any Claude Code project to get grounding on Agent Mesh development:

```
.claude/skills/agent-mesh/
├── SKILL.md                    # Router — maps questions to references
└── references/
    ├── agents.md               # Gotchas addendum (built-in: sam-agent-design)
    ├── workflows.md            # Gotchas addendum (built-in: sam-workflow-design)
    ├── hitl.md                 # Gotchas addendum (built-in: sam-agent-design HIL)
    ├── toolsets.md             # UNIQUE — STR sandbox, tool_cli, cache management
    ├── entrypoints.md          # UNIQUE — event mesh, input_schema, identity
    ├── evals.md                # UNIQUE — workflow eval, HITL workaround, stub data
    ├── deploy.md               # UNIQUE — deploy sequence, cache clearing
    ├── testing.md              # UNIQUE — testing pyramid, deterministic vs eval
    ├── sam-cli.md              # UNIQUE — full command reference
    └── project-structure.md    # Manifest, directory layout, gotchas
```

60% of the skill is unique content not covered by Agent Mesh's built-in skills.
40% adds real-world gotchas to the built-in design guides.

### The SDD flow we followed
```
spec.md → PLAN.md → tasks.md → implement → sam eval → iterate
                                    ↑
                            constitution.md (rules from failures)
```

---

## 3. Feedback for Solace

Concrete product feedback grounded in real build experience.

| Doc | Purpose |
|-----|---------|
| [solace-sdd-proposal.md](docs/feedback/solace-sdd-proposal.md) | Full proposal: DX gap analysis, skill architecture, SDD loop, friction points, competitive positioning, roadmap |

### Top 3 quick wins
1. **Publish built-in skills externally** — 30 skills exist in the desktop app but aren't
   available to Claude Code/Cursor/Copilot users. Biggest DX win.
2. **Fix token invalidation** — org-level session exclusivity requires 4+ token regenerations
   during setup. Most disruptive DX issue.
3. **Fix HITL config isolation** — `toolsetConfigs.hil` leaks across agents sharing a toolset.

### Top 3 DX gaps
1. No Agent Mesh MCP server (Broker MCP has 54 tools, EP MCP has CRUD — Agent Mesh has nothing)
2. STR sandbox blocks host filesystem in desktop app (`execute_sql_query` only in K8s STR)
3. A2A proxy not declarative config (can't manage the full mesh as code)

### 11 friction points (ranked)
See [solace-sdd-proposal.md Part 4](docs/feedback/solace-sdd-proposal.md#part-4--dx-friction-points-from-real-build)
for the complete list with severity and evidence.

---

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
