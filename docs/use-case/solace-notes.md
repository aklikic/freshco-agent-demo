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

## Likely interview questions (prepared answers)

### 1. Explain queue vs log; when would you pick each?

**Queue** (Solace, RabbitMQ): messages delivered to consumers and acknowledged. Once consumed, they're gone. Supports exclusive, non-exclusive (competing consumers), and partitioned queues. Best for **command-style workloads** — task distribution, request processing, work queues where each message should be handled exactly once.

**Log** (Kafka, Pulsar): messages appended to a durable, ordered, replayable log. Consumers track offsets and can re-read. Best for **event sourcing, analytics pipelines, replay/reprocessing**, and when multiple consumers need independent reads over time.

**When to pick each:**
- Queue when you need: guaranteed once-delivery, TTL/expiry, DMQ for poison messages, protocol diversity (MQTT/AMQP/JMS/REST), low-latency routing. Example: our WMS transfer commands — process once, expire if stale.
- Log when you need: replay, event sourcing, stream processing, long-term retention, compacted topics. Example: analytics pipeline that reprocesses historical shipment delays.
- Both when you need routing + replay. Solace now covers both: broker for queues + Nisshi acquisition for Kafka-compatible streaming on object storage.

**Demo tie-in:** Our `q.wms.transfers` is a queue with TTL (10 min) and DMQ — if the transfer proposal is stale, it expires. A log wouldn't give us that natively.

---

### 2. How do you guarantee ordering and parallelism? (partitioned queues)

**Problem:** You need per-store ordering (transfers for store 042 processed in sequence) but also want parallelism across stores.

**Solution — partitioned queues:**
- `q.wms.transfers` has 3 partitions, keyed on `storeId`.
- Messages with the same `storeId` always land on the same partition → ordered.
- Different stores can be processed in parallel across partitions.
- Each partition has exactly one active consumer at a time (exclusive within partition).

**What if a consumer dies?** The partition is reassigned to another consumer. Unacknowledged messages are redelivered. No data loss, ordering preserved.

**Demo tie-in:** We publish two transfer requests for store 042 back-to-back. The WMS consumer processes them in order. Meanwhile, a transfer for store 017 on a different partition processes in parallel.

---

### 3. How do you solve dual write? (outbox + CDC)

**The problem:** A service needs to update its database AND publish an event. If either fails, you get inconsistency — the DB says one thing, the event stream says another.

**Solutions (ranked by preference):**

1. **Transactional outbox + CDC (best):** Write the event to an "outbox" table in the same DB transaction as the business data. A CDC connector (Solace has Debezium-based Micro-Integrations for Oracle, SQL Server, PostgreSQL) tails the DB change log and publishes to the broker. Exactly-once from the app's perspective — if the transaction commits, the event will be published.

2. **XA / distributed transactions (legacy):** Solace supports XA via JMS. Both the DB and broker participate in a 2-phase commit. Works but adds latency and operational complexity. Use when you have existing XA infrastructure (e.g. Java EE app servers).

3. **Listen-to-yourself / event-carried state transfer:** Publish the event first, then update state by consuming your own event. Works for event-sourced systems but changes the programming model.

**When asked:** "We recommend outbox + CDC as the default. Solace's Micro-Integrations make this turnkey for the big three RDBMS. XA is there for legacy compatibility. For greenfield, event-first architectures avoid the dual-write problem entirely."

---

### 4. Customer has Kafka — why Solace?

**Never position as a Kafka replacement.** Position as complementary:

| Kafka excels at | Solace excels at |
|----------------|-----------------|
| High-throughput streaming & analytics | Smart routing (topic hierarchy + wildcards) |
| Event sourcing & replay | Multi-protocol (MQTT, AMQP, JMS, REST, WS, SMF) |
| Stream processing (Kafka Streams, Flink) | Guaranteed messaging with queues (TTL, DMQ, priorities) |
| Ecosystem (connectors, schema registry) | Event Mesh — multi-cloud/hybrid routing |
| Log compaction for materialized views | Protocol translation without code |

**The pitch:**
- "Kafka is your data backbone for analytics and streaming. Solace is your operational nervous system for real-time routing, IoT ingress, and cross-protocol integration."
- "You don't rip out Kafka. Solace has a Kafka bridge. Events flow between both. Use each where it's strongest."
- With the Nisshi acquisition, Solace now also offers Kafka-API-compatible streaming — so customers who want to consolidate have a path, but it's not the lead message.

**Objection — 'we're standardized on Kafka':**
- "Great — Kafka bridge means Solace events appear as Kafka topics and vice versa. No re-architecture."
- "Where Kafka gets painful: 10,000 IoT devices over MQTT, request-reply patterns, guaranteed delivery with TTL/DMQ, or routing events across clouds without topic replication."
- IBM acquired Confluent (March 2026) — creates lock-in concern for Confluent customers. Solace is independent.

---

### 5. How does Agent Mesh differ from LangGraph / Bedrock AgentCore / Azure Foundry?

| Dimension | Agent Mesh | LangGraph | Bedrock AgentCore | Azure AI Foundry |
|-----------|-----------|-----------|-------------------|-----------------|
| **Core model** | Event-driven, message-routed agents on a broker | Graph-based agent orchestration | Managed agent runtime on AWS | Azure-hosted AI services |
| **Multi-framework** | Yes — A2A proxy connects any framework | No — LangGraph only | No — Bedrock only | No — Azure only |
| **Multi-LLM** | Any LLM provider | Any (via LangChain) | AWS models + limited 3rd party | Azure OpenAI + limited |
| **Deterministic workflows** | Yes — DAG workflows alongside LLM orchestrator | Yes — StateGraph | Limited — step functions | Prompt flow (limited) |
| **HITL** | Built-in per tool, role-aware | Manual implementation | Manual | Manual |
| **Governance** | Token budgets, RBAC, audit, evals | None built-in | CloudWatch + IAM | Azure RBAC + monitoring |
| **Event-driven trigger** | Native — agents subscribe to topics/queues | Requires external trigger | EventBridge integration | Event Grid integration |
| **Eval framework** | Built-in (`sam eval`, Experiment Lab) | LangSmith (separate product) | None built-in | None built-in |

**Key differentiator:** Agent Mesh is the only platform where agents communicate over an enterprise event broker with topic-based routing, guaranteed delivery, and fan-out — not just API calls. Agents are **event-driven by default**, not prompt-driven.

**Honest caveat:** Agent Mesh is newer, smaller ecosystem, fewer production references. LangGraph has the largest developer community. Bedrock/Azure have cloud-native integration advantages in their ecosystems.

---

### 6. How do you govern agents built in other frameworks?

**A2A proxy — governance at the edge:**
- External agents (e.g. our LangGraph ReplenishmentAgent) connect via the A2A protocol through a proxy.
- The proxy provides: token tracking, audit logging, access control, timeout enforcement.
- From the workflow's perspective, the external agent is just another node — same routing, same observability.

**What you CAN govern:**
- Token usage per call (tracked at proxy)
- Which agents/users can invoke it (RBAC)
- Timeout and retry policy
- Audit trail of inputs/outputs
- Budget enforcement at the edge

**What you CANNOT govern (be honest):**
- Internal tool calls within the external agent (opaque)
- Token usage breakdown by tool inside the agent
- Content guardrails on intermediate reasoning
- Memory/session management inside the agent

**The message:** "Agent Mesh governs at the boundary. For full observability, build agents natively in Agent Mesh. For agents you don't control — partner APIs, legacy Python agents, third-party services — the A2A proxy gives you the enterprise controls you need at the integration point. It's the same pattern as an API gateway for microservices."

---

### 7. What happens if a workflow crashes mid-way?

**Honest answer — this is a known gap:**

Agent Mesh workflows do **not** have durable execution (checkpoint/resume). If the runtime crashes mid-workflow:
- The triggering message was already ACK'd → no automatic redelivery from the broker.
- In-flight state (agent memory, partial results) is lost.
- The workflow does not resume from where it left off.

**Mitigations we use in the demo:**

1. **Idempotent steps:** Each agent can be re-invoked safely. The ImpactAgent re-queries inventory (same result). The WMS consumer deduplicates on `transferId`.

2. **Source-system retry:** The logistics system periodically re-publishes unresolved delays. The workflow deduplicates on `shipmentId`.

3. **Short workflows:** Our entire flow completes in seconds (except HITL). The crash window is small.

**For production / long-running workflows:**
- Publish intermediate events to the broker as checkpoints. A recovery workflow resumes from the last published step.
- Use Temporal or Restate for workflows involving money, multi-step approvals, or processes spanning hours/days.
- Agent Mesh orchestrates the agents; Temporal owns the durable execution. They're complementary.

**The message:** "For short, event-triggered workflows like stock-out detection, idempotency + source retry is sufficient. For payment processing or multi-day approval chains, we'd pair Agent Mesh with Temporal — agents on the mesh, durability in Temporal."

---

### 8. Walk me through a POC plan for a retailer.

**Week 1 — Discovery & scope (pre-sales + customer):**
- Identify 1-2 high-value event-driven use cases (e.g. stock-out response, price change propagation, promotion activation).
- Map current integration landscape: what messaging (MQ, Kafka, REST polling?), what pain (latency, lost messages, manual processes?).
- Define success criteria: latency target, message loss tolerance, number of systems integrated.
- Choose the demo scenario: pick something visible and painful.

**Week 2 — Environment & event design:**
- Provision Solace Cloud (free tier for POC).
- Design topic taxonomy with the customer (`{domain}/{entity}/{verb}/{region}/{id}`).
- Model events in Event Portal. Export AsyncAPI specs.
- Set up broker infrastructure: queues, subscriptions, DMQ, ACLs.

**Week 3 — Build & integrate:**
- Connect 1-2 real systems (or realistic simulators if data access is slow).
- Build the agent workflow: trigger → assess → decide → act.
- Demonstrate fan-out, ordering, resilience (kill a consumer, show redelivery).
- If agents are in scope: deploy Agent Mesh, show HITL, evals, token tracking.

**Week 4 — Prove & present:**
- Run the POC end-to-end with customer stakeholders watching.
- Show metrics: latency (event → action), message delivery guarantee, audit trail.
- Run evals (`sam eval`) as a CI-gate demo — "this is how you prevent AI regression."
- Present findings, gap analysis, and production roadmap.

**Key framing:** "The POC isn't just a demo — it's the first sprint of your production system. Everything we build is reusable."

---

### 9. Tell me about a deal you helped win (MEDDPICC).

*(Adapt to your own experience. Structure the answer using MEDDPICC:)*

- **Metrics:** What measurable outcomes did the customer care about? (e.g. "reduce stock-out response from 4 hours to 30 seconds")
- **Economic Buyer:** Who controlled the budget? (e.g. VP Supply Chain, CTO)
- **Decision Criteria:** What technical/business criteria drove the choice? (e.g. multi-protocol, guaranteed delivery, cloud-native)
- **Decision Process:** How did they evaluate? (e.g. POC → technical review board → procurement)
- **Paper Process:** What was the procurement timeline? (e.g. 6-week security review, 2-week legal)
- **Identify Pain:** What specific pain did you solve? (e.g. "lost orders due to message loss in their REST-based integration")
- **Champion:** Who inside the customer advocated for Solace? (e.g. lead architect who'd used Solace at a previous company)
- **Competition:** Who else was in the running? (e.g. Confluent, IBM MQ, cloud-native options)

**Template answer:** "At [company], the supply chain team was losing €X per month due to [pain]. The economic buyer was [role]. Our champion was [role] who'd seen [specific Solace capability] solve this before. We ran a 3-week POC proving [metric]. The competition was [X] — we won because [differentiator: e.g. multi-protocol support meant they didn't need to rewrite their MQTT IoT layer]. The deal closed in [timeline]."

---

### 10. How would you handle a technical objection you can't answer?

**Framework (honest, structured):**

1. **Acknowledge:** "That's a great question. I want to give you an accurate answer rather than guess."
2. **Explore:** "Can you help me understand the specific use case behind that question?" (Often the real concern is different from the stated objection.)
3. **Partial answer if possible:** Share what you do know. "I know Solace supports X, but I'm not certain about the specific behavior in your scenario."
4. **Commit to follow-up:** "I'll get you a definitive answer from our engineering team by [specific date]." Write it down visibly.
5. **Deliver:** Follow up on time, even if the answer is "we don't support that yet — here's the workaround."

**What NOT to do:**
- Never bluff. Technical audiences smell it instantly and you lose all credibility.
- Never say "I'll check" and then forget. That's worse than not knowing.
- Never dismiss the question. If they're asking, it matters to them.

**Credibility play:** Saying "I don't know, but I'll find out" actually builds trust — it signals that everything else you said is reliable.

---

### 11. How would you make this multi-region HA?

*(See the detailed section above: "Multi-region HA — how the FreshCo demo would scale")*

**Short answer:**
- **Event Mesh + DMR** connects brokers across regions. Topics replicate automatically.
- **Topic taxonomy** has `{country}` as a routing key by design — `NL/>` to Region A, `DE/>` to Region B.
- **Agent Mesh per region**, active-active. Each handles its country's events.
- **Partitioned queues** maintain per-store ordering regardless of which region processes.
- **On failover:** surviving region subscribes to `/>` and catches everything.

**Honest challenges:** Lost in-flight workflows (no durable execution), agent memory is region-local, cross-region transfers add latency, RBAC needs region-aware scoping.

---

### 12. The topic taxonomy has a {country} level — why?

It's the **regional routing key for Event Mesh**, not just a label.

- `logistics/shipment/delayed/NL/>` → routes to the Netherlands broker/agents.
- `logistics/shipment/delayed/DE/>` → routes to the Germany broker/agents.
- On failover, the surviving region subscribes to `logistics/shipment/delayed/>` and catches everything.
- Wildcard subscriptions at different levels enable flexible fan-out: by country, by store, or globally.

**Design principle:** "Encode routing intent into the topic hierarchy. Every level should be filterable and meaningful — not just human-readable, but machine-routable."

---

### 13. Why did you choose a deterministic workflow instead of letting the LLM orchestrate?

**Three reasons:**

1. **Auditability:** A fixed DAG (impact → severity → replenishment → approval → execute) produces the same execution path every time. You can prove to compliance that the approval step always runs for high-severity transfers. An LLM orchestrator might skip steps or reorder them unpredictably.

2. **Cost:** Each LLM orchestration decision costs tokens. Our workflow has 5 steps — that's 5 unnecessary LLM calls if the routing is deterministic. We use LLM reasoning only inside agent nodes where it adds value (interpreting inventory data, formulating transfer proposals).

3. **Reliability:** LLMs hallucinate. For a workflow that moves inventory and costs money, you want the control flow to be deterministic. The LLM adds intelligence within each step; the workflow guarantees the steps execute correctly.

**When WOULD you use the LLM orchestrator?** When the task is genuinely open-ended — customer support triage, research tasks, creative problem-solving where the path isn't known in advance.

---

### 14. What's your biggest concern about Agent Mesh / Solace?

*(Show self-awareness — interviewers respect honesty.)*

1. **Ecosystem maturity:** Agent Mesh is newer than LangChain/LangGraph. Fewer tutorials, community examples, and Stack Overflow answers. Developers default to what they know.

2. **Production references:** Few named customers publicly running Agent Mesh in production (Apex Lubrication is the main one). Enterprise buyers want to see peers succeeding.

3. **Durable execution gap:** No checkpoint/resume for workflows. For long-running, money-moving processes, you need Temporal/Restate alongside Agent Mesh. This is a real architectural limitation, not just a missing feature.

4. **Developer experience gaps:** No Agent Mesh MCP server, no Claude Code skill for agent config. The harness story is strong for messaging (Broker MCP, EP MCP) but incomplete for the agent layer.

**How I'd frame it to customers:** "Agent Mesh is the strongest governance + event-driven agent platform I've seen, but it's early. If you need battle-tested community tooling today, LangGraph is ahead. If you need enterprise governance, event-driven architecture, and multi-framework interop, Agent Mesh is the right bet — and it's maturing fast."

---

### 15. How would you demo this to a non-technical buyer in 5 minutes?

**Structure: Problem → Pain → Solution → Proof → Ask**

1. **Problem (30s):** "Your trucks are sometimes late. When that happens, shelves go empty and you lose revenue."
2. **Pain (30s):** "Today, a store manager notices hours later, calls around, manually arranges a transfer. It's slow, inconsistent, and nobody knows it happened."
3. **Solution (1 min):** "We built an automated system. The moment the logistics system reports a delay, AI agents assess which products will run out, propose a transfer from a nearby store, and route it for approval — all in under 30 seconds." *(Show the sequence diagram, not code.)*
4. **Proof (2 min):** Trigger the event. Show the agents working in the workflow visualizer. Show the approval card. Show the WMS receiving the transfer command. "Every step is logged and auditable."
5. **Ask (1 min):** "This is one use case. The same platform handles price changes, promotion activations, supplier alerts — any event that needs fast, governed, automated response. Where would you like to start?"
