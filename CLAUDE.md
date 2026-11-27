# FreshCo Stock-out Firefighter — Solace Agent Mesh demo

## Why this project exists
A demo to support an application for a **Solace Solutions Engineer (pre-sales) role in EMEA**.
It must show Solace's differentiators *and* a modern AI-harness developer experience
(spec-driven development with Claude Code + Solace skills + MCP servers).

Two demo modes share one codebase:
- **DevEx demo (~20 min, technical audience):** build the solution live from a spec with Claude Code.
- **Business demo (~5–15 min, buyers/execs):** run the event-driven agent flow end to end.

See:
- `sdd/spec.md` — what we built (technology-agnostic)
- `sdd/plan.md` — how we built it (Solace architecture + decisions)
- `sdd/tasks.md` — ordered implementation tasks with exit criteria
- `presentation/demo-script.md` — DevEx and business demo scripts
- `setup-log.md` — detailed build log with DX findings
- `docs/solace-dx-feedback.md` — DX feedback for Solace (14 friction points)
- `docs/ci-cd.md` — CI/CD pipeline guide
- `docs/sdd-methodology.md` — SDD process and modular domain extension
- `docs/solace-sdd-getting-started.md` — how to use the skill
- `.claude/skills/agent-mesh/references/constitution.md` — development rules

## Scenario (fictional — never use a real retailer's name, logo or data)
FreshCo is a fictional Dutch grocery chain. A delivery truck to **store 042** is 3 hours late.
Agents determine which SKUs will run out before arrival, propose a fix (stock transfer from a
nearby store), a human approves, and a transfer command is executed — all triggered by an event,
not a chat prompt.

## Architecture

> Full diagrams in `sdd/spec.md` (sequence diagram) and `sdd/plan.md` (Mermaid flowcharts).

```mermaid
flowchart TD
    SIM[Truck Simulator<br/>MQTT] -->|1. ShipmentDelayed| FAN{Topic fan-out}
    FAN --> Q1[q.storeops.delays]
    FAN -.-> Q2[q.analytics.delays]
    FAN -.-> Q3[q.audit.all]

    Q1 -->|2. entrypoint| IA[ImpactAgent<br/>inventory + sales<br/>stubbed tools]
    IA -->|3. severity| SW{Switch:<br/>low / medium / high}

    SW -->|low| LOG[Log only<br/>no transfer]
    SW -->|medium| RA_M[ReplenishmentAgent<br/>auto-approve]
    SW -->|high| RA_H[ReplenishmentAgent]
    RA_H --> AA[ApprovalAgent<br/>HITL + threshold<br/>store mgr ≤ €500]

    RA_M -->|4. publish| PUB[TransferRequested<br/>store/transfer/requested]
    AA -->|5. approved| PUB

    PUB --> Q4[q.wms.transfers<br/>partitioned, DMQ, TTL]
    Q4 -->|6.| WMS[WMS Consumer<br/>idempotent, dedupe]

    style SIM fill:#3498db,color:#fff
    style AA fill:#f39c12,color:#fff
    style WMS fill:#27ae60,color:#fff
    style Q4 fill:#e74c3c,color:#fff
    style SW fill:#9b59b6,color:#fff
```

## Topic taxonomy

Convention: `{domain}/{entity}/{verb}/{country}/{storeId}/{id}` — defined in `sdd/spec.md` section 6.

## Key points the demo must prove (map every feature to one)
1. Fine-grained topics + multi-protocol (MQTT in, SMF/JMS out)
2. Pub/sub between apps, queues within apps (fan-out to 3 queues)
3. Agent Mesh as hub across frameworks (A2A proxy — deferred in this demo, T44)
4. Dynamic orchestration vs deterministic workflow (workflow used here, on purpose)
5. Human-in-the-loop + RBAC + audit
6. Ordering per key + parallelism (partitioned queue)
7. Resilience (kill a consumer → redelivery, no loss)
8. Governance: token usage/budgets per agent
9. Evals as CI gate (Experiment Lab model comparison: frontier vs cheaper)

## Honest limitations to state if asked (credibility > hype)

> Full gap analysis with workarounds in `sdd/plan.md` "Gaps identified" section.

- No documented durable execution / checkpoint-resume for workflows → use idempotent steps;
  Temporal/Restate for long-running money-moving processes.
- Agents behind the A2A proxy are governed at the edge only (no internal tool tracing/token budgets).
- No built-in content guardrails (PII, prompt injection) → AI gateway (Kong/Gravitee) pattern.
- Few named production Agent Mesh customers yet (public: Apex Lubrication, US).
- RBAC controls tool/agent access, not who can approve HITL actions or value-based thresholds
  (e.g. store mgr ≤ €500) → custom approval-router logic needed.
- No Agent Mesh MCP server → `sam` interaction is CLI only. We built a skill
  (`.claude/skills/agent-mesh/`) as a workaround — 21 files, 13 references + constitution.

## Working rules for Claude Code in this repo
- **Verify against current Solace docs before writing config.** Agent Mesh changes fast
  (runtime moved from Python/ADK to Go in the 3rd generation). Findings are captured in
  `setup-log.md` and `.claude/skills/agent-mesh/references/constitution.md`.
- **Broker changes via MCP: propose first, wait for my approval, then apply.** Never delete queues.
- **Use git checkpoints:** each demo step lives on its own branch (`step-1-spec`, `step-2-codegen`, …)
  so a live demo can jump forward if an AI step goes sideways.
- Keep secrets in `.env` (gitignored). Never commit API tokens. Never paste tokens into chat.
- All data is synthetic. Keep datasets small and readable on screen.
- Prefer clarity on stage over cleverness: short files, obvious names, logs that tell the story.

## Stack (confirmed Nov 2026)
- Solace Cloud free tier (broker + Event Portal) or local broker in Docker
- Solace Agent Mesh (desktop app or `pip install solace-agent-mesh`; check current install path)
- Solace agent skills (Claude Code):
  - `solace-application-development` — generates JCSMP + Python messaging apps from best practices
  - `solace-topic-best-practices` — topic hierarchy guidance
  - Install: `/plugin marketplace add SolaceProducts/agent-plugins` then `/plugin install solace-messaging-skills@solace-agent-plugins`
  - Note: these are for *messaging app development*, NOT for Agent Mesh agent/workflow config
- Broker MCP server (GA): SolaceProducts/solace-broker-mcp — 60 tools (32 read, 28 write)
  - Write tools need `enable_write_tools: true` in config
- Event Portal Designer MCP server (EA): SolaceProducts/solace-platform-mcp
  - CRUD for domains, apps, events, schemas; AsyncAPI export broken (see DX feedback #7)
- No Agent Mesh MCP server exists — all `sam` interaction is CLI only
- Gemini as LLM provider (model: `gemini-pro` in Agent Mesh, configured in desktop app Models UI)
- Agent Mesh desktop app (install: `curl | sh`, platform API: localhost:8800)
- Tools use hardcoded demo data (STR sandbox can't access host filesystem)
- LangGraph/A2A for ReplenishmentAgent: **deferred** (T44) — currently native Agent Mesh agent
- SQLite seed data exists (`data/seed.py`) but not used by agents — stubbed instead
