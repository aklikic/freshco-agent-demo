# FreshCo Stock-out Firefighter — Solace Agent Mesh demo

## Why this project exists
A demo to support an application for a **Solace Solutions Engineer (pre-sales) role in EMEA**.
It must show Solace's differentiators *and* a modern AI-harness developer experience
(spec-driven development with Claude Code + Solace skills + MCP servers).

Two demo modes share one codebase:
- **DevEx demo (~20 min, technical audience):** build the solution live from a spec with Claude Code.
- **Business demo (~5–15 min, buyers/execs):** run the event-driven agent flow end to end.

See:
- `docs/use-case/spec.md` — what we're building (technology-agnostic)
- `docs/use-case/PLAN.md` — how we're building it (Solace architecture + decisions)
- `docs/use-case/tasks.md` — ordered implementation tasks with exit criteria
- `docs/use-case/demo-script.md` — DevEx and business demo scripts
- `docs/sdd/constitution.md` — development rules distilled from real build experience
- `docs/sdd/setup-log.md` — detailed build log with DX findings
- `docs/feedback/solace-sdd-proposal.md` — product feedback for Solace

## Scenario (fictional — never use a real retailer's name, logo or data)
FreshCo is a fictional Dutch grocery chain. A delivery truck to **store 042** is 3 hours late.
Agents determine which SKUs will run out before arrival, propose a fix (stock transfer from a
nearby store), a human approves, and a transfer command is executed — all triggered by an event,
not a chat prompt.

## Architecture

> Full diagrams in `docs/spec.md` (sequence diagram) and `docs/PLAN.md` (Mermaid flowcharts).

```
Truck simulator --MQTT--> logistics/shipment/delayed/NL/{storeId}/{shipmentId}
                               │  (topic → queue fan-out)
        ┌──────────────────────┼───────────────────────┐
  q.storeops.delays      q.analytics.delays        q.audit.all
        │
  Agent Mesh workflow (event-triggered via entrypoint, deterministic DAG)
    1. ImpactAgent      — queries inventory + sales (stubbed tools) → at-risk SKUs
    2. Switch node      — severity low / medium / high
       ├── low:    log only, no transfer
       ├── medium: ReplenishmentAgent → auto-approve (logged) → publish
       └── high:   ReplenishmentAgent → ApprovalAgent (HITL) → publish
    3. ReplenishmentAgent — native Agent Mesh agent (LangGraph/A2A swap deferred: T44)
    4. ApprovalAgent      — approval-router (custom threshold: store mgr ≤ €500)
                            + submit_transfer (stubbed; real HITL: Phase 5+)
    5. Publish command  — store/transfer/requested/{storeId}/{transferId}
    Error handling: retry_strategy + on_exit handlers + schema validation retries
        │
  q.wms.transfers (PARTITIONED queue, key = storeId, DMQ, TTL 10 min)
        │
  Mock WMS consumer (idempotent, dedupe on transferId)
```

## Topic taxonomy

Convention: `{domain}/{entity}/{verb}/{country}/{storeId}/{id}` — defined in `docs/spec.md` section 6.

## Key points the demo must prove (map every feature to one)
1. Fine-grained topics + multi-protocol (MQTT in, SMF/JMS out)
2. Pub/sub between apps, queues within apps (fan-out to 3 queues)
3. Agent Mesh as hub across frameworks (LangGraph agent via A2A proxy)
4. Dynamic orchestration vs deterministic workflow (workflow used here, on purpose)
5. Human-in-the-loop + RBAC + audit
6. Ordering per key + parallelism (partitioned queue)
7. Resilience (kill a consumer → redelivery, no loss)
8. Governance: token usage/budgets per agent
9. Evals as CI gate (Experiment Lab model comparison: frontier vs cheaper)

## Honest limitations to state if asked (credibility > hype)

> Full gap analysis with workarounds in `docs/use-case/PLAN.md` "Gaps identified" section.

- No documented durable execution / checkpoint-resume for workflows → use idempotent steps;
  Temporal/Restate for long-running money-moving processes.
- Agents behind the A2A proxy are governed at the edge only (no internal tool tracing/token budgets).
- No built-in content guardrails (PII, prompt injection) → AI gateway (Kong/Gravitee) pattern.
- Few named production Agent Mesh customers yet (public: Apex Lubrication, US).
- RBAC controls tool/agent access, not who can approve HITL actions or value-based thresholds
  (e.g. store mgr ≤ €500) → custom approval-router logic needed.
- No Agent Mesh MCP server or Claude Code skill → all `sam` interaction is CLI; no grounding
  for agent/workflow config generation.

## Working rules for Claude Code in this repo
- **Verify against current Solace docs before writing config.** Agent Mesh changes fast
  (runtime moved from Python/ADK to Go in the 3rd generation). Notes in `docs/solace-notes.md`
  are research summaries as of Nov 2026 — treat them as hints, not truth.
- **Broker changes via MCP: propose first, wait for my approval, then apply.** Never delete queues.
- **Use git checkpoints:** each demo step lives on its own branch (`step-1-spec`, `step-2-codegen`, …)
  so a live demo can jump forward if an AI step goes sideways.
- Keep secrets in `.env` (gitignored). Never commit API tokens.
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
  - CRUD for domains, apps, events, schemas; can export AsyncAPI
- No Agent Mesh MCP server exists — all `sam` interaction is CLI only
- Gemini 2.5 Pro as LLM provider (model: `gemini-pro` in Agent Mesh)
- Agent Mesh desktop app v2.588.1 (install: `curl | sh`, platform API: localhost:8800)
- Tools use hardcoded demo data (STR sandbox can't access host filesystem)
- LangGraph/A2A for ReplenishmentAgent: **deferred** (T44) — currently native Agent Mesh agent
- SQLite seed data exists (`data/seed.py`) but not used by agents — stubbed instead
