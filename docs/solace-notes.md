# Solace research notes (summary as of Nov 2026 — verify before relying on details)

## Company & market
- Ottawa-based; >USD 100M ARR (2024); majority owner Bridge Growth Partners (USD 790M continuation vehicle, May 2026).
- Positioning: "real-time data platform for the agent-native enterprise".
- Core verticals: capital markets/banks, retail, manufacturing/CPG, telco, airlines/transport, government.
- EMEA strongest in DACH retail. Logos: Schwarz Group, EDEKA, HORNBACH (2025), Lufthansa Cargo,
  Deichmann, SBB, Heineken, JDE Peet's, Danone, SEW-EURODRIVE, Groupe Rocher, Intermarché, Finalto (UK).
- NL: Heineken, JDE Peet's; no recent named Dutch win found.
- Market event: IBM acquired Confluent (March 2026) — opportunity with Confluent customers.

## Platform
- Event Broker: hierarchical topics + wildcards, queues (exclusive / non-exclusive / partitioned),
  guaranteed + direct messaging, replay log, transacted sessions, XA via JMS, MQTT/AMQP/JMS/REST/WS/SMF.
- Event Mesh: dynamic message routing across sites/clouds.
- Event Portal: design/catalog/govern events, AsyncAPI export, AI Design Assistant, MCP server (EA).
- Micro-Integrations: incl. Debezium-based CDC (Oracle, SQL Server, PostgreSQL) → outbox pattern.
- Fall 2026: acquired assets of Nisshi.io — Kafka-API-compatible diskless streaming on object storage;
  "stream data processing"; Broker MCP server; Agent Mesh desktop app.
- Connectors: Spark, Beam, Kafka bridge, Microsoft Fabric Eventstream (preview).

## Agent Mesh
- Agent dev + runtime platform: build, test, deploy, observe, improve.
- MCP + A2A; any LLM. External agents join via A2A proxy (A2A over HTTPS ↔ A2A over event mesh).
- Native runtime: 2nd gen on Google ADK (Python); 3rd gen rewritten in Go; tools SDK in Go/Python.
- Orchestration: LLM orchestrator (dynamic) + workflows (DAG, deterministic, exit handlers/rollback).
- Memory: sessions (memory/local/shared DB), artifacts, long-term memory (facts, preferences, summaries).
- Governance: SSO, RBAC, user-delegated access, action-level permissions, HITL approvals, audit,
  token observability + budgets, decision models (can run on open-weight models).
- Observability: OpenTelemetry, workflow/agent visualizer.
- Evals: datasets, heuristic + LLM-as-judge evaluators, experiments, run history; `sam eval` CLI;
  Web UI Experiment Lab with side-by-side model comparison.
- Community (Apache 2.0) vs Enterprise (SSO, RBAC, data mgmt, workflow viewer, no-code builder, support).
  Free to try; free for companies < USD 25M revenue.

## Gaps / honest answers
- No documented durable execution (checkpoint/resume) → idempotency; Temporal/Restate for long-running.
- Proxy-connected agents governed at edge only.
- No built-in content guardrails → AI gateway (Kong/Gravitee partnerships).
- Few public production Agent Mesh references.
- Proprietary + smaller ecosystem vs Kafka.

## Positioning vs Kafka / Pulsar
- Kafka = distributed log (streaming, replay, analytics, ecosystem). Solace = smart router (routing,
  queues, protocols, guaranteed delivery, hybrid mesh). Pulsar = log with compute/storage split + queues.
- Win as complementary to Kafka, not as replacement (now also own Kafka-compatible streaming).

## Multi-region HA — how the FreshCo demo would scale

Built as a single-region demo, but architecturally ready for multi-region. Good interview
talking point: "you showed NL — what if FreshCo also operates in Germany?"

**How it works:**
- Event Mesh + DMR connects brokers across regions. Topics replicate automatically.
- Topic taxonomy has `{country}` level by design: `logistics/shipment/delayed/NL/>` routes to
  Region A, `/DE/>` to Region B. On failover, surviving region subscribes to `/>`.
- Agent Mesh instance per region (active-active). Each handles its country's events. On failover,
  surviving agents pick up replicated messages.
- Partitioned queues: storeId key ensures per-store ordering regardless of which region processes.
- Inventory DB per region. ReplenishmentAgent (separate service) can federate queries across regions.
- HITL approval routes to the approver's region. Failover: card appears in surviving region.

**Honest challenges:**
- Lost in-flight workflows: ShipmentDelayed is ACK'd on consume (can't hold unacked through
  HITL approval). Region dies → message gone, workflow gone, no redelivery. Mitigations:
  publish intermediate events as recovery checkpoints, source system re-publishes unresolved
  delays, or use durable execution (Temporal/Restate). Not solved in demo.
- Agent memory (sessions, artifacts, in-flight state) is region-local. On failover, workflow
  replays from scratch — deterministic tools reach the same result, but HITL approvals in
  progress are lost and re-requested. Production fix: shared memory store with cross-region
  replication or externalize state to the event stream.
- Cross-region transfers add latency + data consistency complexity.
- RBAC needs region-aware scoping (NL manager can't approve DE transfers).

**Key point:** the topic taxonomy `{domain}/{entity}/{verb}/{country}/{storeId}/{id}` was
designed for this from the start — `{country}` is the regional routing key, not just a label.

See `docs/PLAN.md` section D8 for the full architecture diagram.

## Likely interview questions (prepare answers)
1. Explain queue vs log; when would you pick each?
2. How do you guarantee ordering and parallelism? (partitioned queues)
3. How do you solve dual write? (outbox + CDC micro-integration; XA if legacy)
4. Customer has Kafka — why Solace?
5. How does Agent Mesh differ from LangGraph / Bedrock AgentCore / Azure Foundry?
6. How do you govern agents built in other frameworks?
7. What happens if a workflow crashes mid-way?
8. Walk me through a POC plan for a retailer.
9. Tell me about a deal you helped win (MEDDPICC).
10. How would you handle a technical objection you can't answer?
11. How would you make this multi-region HA? (see section above)
12. The topic taxonomy has a {country} level — why? (regional routing key for event mesh)
