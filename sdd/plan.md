# Implementation Plan

> Derived from [spec.md](spec.md). This document covers *how* we build it — platform choices,
> architecture decisions, and the Solace-specific design.

### What changed during build

- **D4 (ReplenishmentAgent):** planned as LangGraph via A2A proxy — built as **native Agent
  Mesh agent**. A2A swap deferred. Architecture diagram shows A2A but actual implementation
  uses `mesh/agents/replenishment-agent.yaml` with the same toolset as ImpactAgent.
- **Tools:** planned as SQL tools querying SQLite — built as **stubbed tools with hardcoded
  data**. STR sandbox blocks host filesystem. `execute_sql_query` binary only in K8s STR.
- **HITL:** `toolsetConfigs.hil` has a **stickiness bug** — leaks across agents sharing a
  toolset. Workaround: separate eval agent without toolset.
- **Entrypoint:** not in original plan — added as T46b. Event mesh entrypoint connects
  desktop Agent Mesh to Solace Cloud broker.
- **Error handling:** added retry_strategy, on_exit handlers, validation_max_retries —
  not in original plan.

See `setup-log.md` for the full build evidence.

## Why Solace

The spec requires: event-driven trigger, fan-out to multiple consumers, cross-framework agent
orchestration, human approval, ordering guarantees, resilience, and auditability. Solace covers
all of these with a single platform:

| Spec requirement | Solace capability |
|-----------------|-------------------|
| Event-driven trigger | Hierarchical topics + MQTT ingress |
| Fan-out to 3 consumers | Topic → queue subscriptions (pub/sub between apps, queues within apps) |
| Agent orchestration | Agent Mesh: workflows (DAG) + LLM orchestrator |
| Cross-framework agents | A2A proxy (LangGraph agent joins the mesh) |
| Human approval | Built-in HITL per tool (`hil` config) via `type: agent` workflow node |
| Ordering + parallelism | Partitioned queues (key = storeId) |
| Resilience | Guaranteed messaging, DMQ, redelivery, TTL |
| Audit | Audit queue (`>` subscription) for broker events + Agent Mesh observability for agent-level decisions |
| Governance | Token budgets, RBAC (Enterprise), evals + Experiment Lab |

## Architecture (simplified — see [Workflow DAG](#workflow-dag-design) for the medium/high split)

```mermaid
flowchart TD
    subgraph Ingress
        TS[Truck Simulator<br/>Python, MQTT]
    end

    subgraph Broker["Solace Event Broker"]
        T1[logistics/shipment/delayed/NL/042/SHP-1001]
        Q1[q.storeops.delays]
        Q2[q.analytics.delays]
        Q3[q.audit.all]
        T2[store/transfer/requested/NL/042/TRF-0007]
        Q4[q.wms.transfers<br/>PARTITIONED key=storeId<br/>DMQ, TTL 10m]
    end

    subgraph AgentMesh["Solace Agent Mesh"]
        WF[Workflow DAG]
        IA[ImpactAgent<br/>SQL tool → SQLite]
        DN[Decision Node<br/>severity: low/med/high]
        A2A[A2A Proxy]
        AA[ApprovalAgent<br/>HITL gate + approval-router]
        PUB[Publish tool<br/>TransferRequested]
    end

    subgraph External
        RA[ReplenishmentAgent<br/>LangGraph, Python<br/>via A2A protocol]
    end

    subgraph Consumers
        WMS[WMS Consumer<br/>Python, idempotent]
        AN[Analytics Consumer]
        AU[Audit Consumer]
    end

    TS -->|1. MQTT publish| T1
    T1 -->|2. fan-out| Q1
    T1 -->|2. fan-out| Q2
    T1 -->|2. fan-out| Q3
    Q1 -->|3. consume| WF
    WF -->|4. agent node| IA
    IA -->|5. at-risk SKUs| DN
    DN -->|6. med/high| A2A
    A2A <-->|7. A2A protocol| RA
    A2A -->|8. proposal| AA
    AA -->|9. approved| PUB
    PUB -->|10. publish| T2
    T2 --> Q4
    Q4 -->|11. consume| WMS
    Q2 --> AN
    Q3 --> AU

    style TS fill:#3498db,color:#fff
    style T1 fill:#9b59b6,color:#fff
    style T2 fill:#9b59b6,color:#fff
    style Q1 fill:#e67e22,color:#fff
    style Q2 fill:#e67e22,color:#fff
    style Q3 fill:#e67e22,color:#fff
    style Q4 fill:#e74c3c,color:#fff
    style RA fill:#1abc9c,color:#fff
    style AA fill:#f39c12,color:#fff
    style WMS fill:#27ae60,color:#fff
```

## Key design decisions

### D1: Deterministic workflow, not LLM orchestrator
The spec's flow is a fixed sequence (impact → severity → replenishment → approval → execute).
Using a DAG workflow gives auditability, predictability, and lower token cost. The LLM orchestrator
is used only inside individual agent nodes where reasoning is needed.

### D2: `type: agent` node for HITL approval
Workflow `type: tool` nodes bypass HITL gates. The intended pattern is to use a `type: agent` node
that calls an ApprovalAgent with HITL-gated tools. The workflow stays deterministic; the agent node
handles the human gate. See [HITL research](#hitl-nuance-in-workflows).

### D3: Custom approval-router for RBAC thresholds
Agent Mesh RBAC controls tool/agent access, not *who can approve* or value-based thresholds.
We implement a custom `approval_router` tool that checks transfer cost against the user's role
before presenting the HITL card. Be transparent in the demo: this is custom logic on top of
built-in primitives.

### D4: ReplenishmentAgent — native first, LangGraph swap later
Built first as a native Agent Mesh agent (same toolset as ImpactAgent) to get the
end-to-end flow working. Then re-implemented in LangGraph and connected via A2A proxy
to demonstrate cross-framework interop. The swap proves Agent Mesh is a hub: same workflow,
different agent runtime, identical behavior. The A2A version is governed at the edge
(token tracking, audit) but cannot trace internal tool calls.

### D5: Partitioned queue for WMS
`q.wms.transfers` is partitioned by `storeId`. This guarantees ordering per store while allowing
parallel consumption across stores. DMQ catches poison messages after 3 retries. TTL = 10 min
ensures stale transfer proposals expire.

### D6: Protocol mix
Truck simulator publishes over MQTT (IoT-style ingress). Agents and WMS consume over SMF
(native Solace protocol). This demonstrates multi-protocol without protocol translation code.

### D7: Self-contained demo

Everything needed to run the demo is in the repo. Clone it, set `.env`, follow the README.

**What's in the repo (self-contained):**
- All agent config, workflow YAML, tool definitions
- Truck simulator, WMS consumer (Python)
- ReplenishmentAgent (LangGraph, Python — runs locally)
- SQLite seed data with deterministic demo scenario
- Infra-as-code scripts to recreate all queues
- `scripts/reset.sh` — purge queues + reseed DB for a clean demo run
- `scripts/preflight.sh` — verify broker, Agent Mesh, LLM provider, queues, seed data
- Fallback git branches per phase (jump forward if a live step goes sideways)

**What's external (real services — the point of the demo):**
- Solace Cloud broker (or local Docker broker via `docker-compose.yml`)
- LLM provider API (frontier + cheaper model)
- Event Portal (DevEx demo only — business demo doesn't touch it)
- GitHub Actions (CI gate demo — `sam eval` also runs locally as backup)

**Seed data is rigged for the demo scenario:** store 042's milk and bread will always
stock out in a 3-hour delay. Store 017 always has surplus. The demo result is
deterministic given the seed data, regardless of which LLM is used — the SQL tool
does the real calculation, the LLM just formats the output.

### D8: Multi-region HA (not built in demo — architecture discussion)

The demo runs single-region, but the design supports multi-region HA. This is a valuable
interview talking point: "how would you scale this to production across regions?"

```mermaid
flowchart TD
    subgraph RegionA["Region A — Netherlands (primary)"]
        BA[Broker A]
        AMA[Agent Mesh A]
        DBA[(Inventory DB — NL stores)]
    end

    subgraph RegionB["Region B — Germany (DR / active-active)"]
        BB[Broker B]
        AMB[Agent Mesh B]
        DBB[(Inventory DB — DE stores)]
    end

    BA <-->|DMR: event mesh<br/>topics replicated| BB
    AMA --> DBA
    AMB --> DBB

    style BA fill:#3498db,color:#fff
    style BB fill:#3498db,color:#fff
    style AMA fill:#e67e22,color:#fff
    style AMB fill:#e67e22,color:#fff
```

**What enables this:**

| Concern | How it works |
|---------|-------------|
| Broker HA | Event Mesh + DMR (Dynamic Message Routing) — brokers connected across regions, topics replicated |
| Message routing | Topic taxonomy `{country}` level: `logistics/shipment/delayed/NL/>` routes to Region A; `/DE/>` to Region B. On failover, the surviving region subscribes to `/>` and catches everything. |
| Agent HA | Agent Mesh instance per region, active-active. Each processes its own country's events. On failover, the surviving region picks up all events from the replicated queues. |
| Partitioned queues | `q.wms.transfers` partitioned by storeId — ordering per store maintained regardless of which region processes it. |
| Data locality | Each region has its own inventory DB for local stores. ReplenishmentAgent (separate service) can query both regions for cross-region surplus. |
| HITL | Approval routes to the approver's region. On failover, approval card appears in the surviving region's Agent Mesh. |

**What would be hard:**

1. **Lost in-flight workflows** — ShipmentDelayed is ACK'd on consume (can't hold it unacked
   through a 45-min HITL approval). If Region A dies mid-workflow, the message is gone — no
   redelivery. The truck delay goes unhandled until the source system re-publishes or a
   monitoring alert fires. Mitigation options: (a) publish intermediate events (ImpactAssessed,
   TransferProposed) to the broker as recovery checkpoints — a recovery workflow resumes from
   the last published step; (b) source system periodically re-publishes unresolved delays,
   workflow deduplicates on shipmentId; (c) durable execution (Temporal/Restate). Not solved
   in this demo.
2. **Agent memory** — session memory, artifacts, and in-flight workflow state are region-local.
   On failover, the replayed workflow re-queries the same data (deterministic) and reaches the
   same conclusion, but any HITL approval in progress is lost and must be re-requested.
   Long-term memory (facts, preferences) is less urgent — eventual consistency is acceptable.
   For production: shared memory store with cross-region replication (e.g. Redis Cluster,
   CockroachDB) or externalize state to the event stream (publish intermediate events).
3. **Cross-region transfers** — ReplenishmentAgent needs federated inventory queries across
   regions. Adds latency and data consistency challenges.
4. **RBAC across regions** — Dutch store manager shouldn't approve German transfers. The
   approval-router tool needs region-aware role scoping.

**Why the topic taxonomy was designed for this:** the `{country}` level in
`{domain}/{entity}/{verb}/{country}/{storeId}/{id}` isn't just for readability — it's the
routing key for regional fan-out. This was a deliberate choice in the spec.

## Workflow DAG design

```mermaid
flowchart TD
    START([Event: ShipmentDelayed]) --> IMPACT

    subgraph IMPACT["type: agent"]
        IA[ImpactAgent<br/>SQL tool queries inventory + sales]
    end

    IMPACT --> DECISION

    subgraph DECISION["type: decision"]
        DN{Severity?}
    end

    DN -->|low| LOG[Log only<br/>No action]
    DN -->|medium| REPLENISH_M
    DN -->|high| REPLENISH_H

    subgraph REPLENISH_M["type: agent (via A2A proxy)"]
        RA_M[ReplenishmentAgent<br/>Find source store, calculate transfer]
    end

    REPLENISH_M -->|auto-approved, logged| PUBLISH

    subgraph REPLENISH_H["type: agent (via A2A proxy)"]
        RA_H[ReplenishmentAgent<br/>Find source store, calculate transfer]
    end

    REPLENISH_H --> APPROVE

    subgraph APPROVE["type: agent"]
        AA[ApprovalAgent<br/>approval_router checks role + cost<br/>submit_transfer has hil.require_approval]
    end

    APPROVE -->|approved| PUB_APPROVED[Publish TransferApproved]
    APPROVE -->|denied| PUB_DENIED[Publish TransferDenied]
    PUB_APPROVED --> PUBLISH
    PUB_DENIED --> DONE2([Complete — no WMS action])

    subgraph PUBLISH["type: tool"]
        PUB[Publish TransferRequested<br/>to store/transfer/requested/...]
    end

    PUBLISH --> DONE([Complete])

    style START fill:#e74c3c,color:#fff
    style DN fill:#f39c12,color:#fff
    style AA fill:#f39c12,color:#fff
    style DONE fill:#27ae60,color:#fff
    style LOG fill:#95a5a6,color:#fff
    style REPLENISH_M fill:#27ae60,color:#fff
```

## Developer experience and gaps

> Build findings moved to [docs/solace-dx-feedback.md](../docs/solace-dx-feedback.md).

## Developer experience: Harness vs Console (build evidence)

```mermaid
pie title Where work happens
    "Claude Code (harness)" : 65
    "Solace consoles (verify/visualize)" : 25
    "Manual / custom code (gaps)" : 10
```

| Phase | Harness (Claude Code) | Console (verify/visualize) | Manual / Gap |
|-------|----------------------|---------------------------|--------------|
| Setup | Install tools, configure MCP, write `.env` | Solace Cloud: create broker service | No MCP/CLI for broker provisioning |
| Event design | EP MCP: create domain, events, schemas, apps, export AsyncAPI | EP console: visual review of catalog | — |
| Code from spec | Generate simulator, WMS, seed data from spec | — | — |
| Infrastructure | Broker MCP (`enable_write_tools: true`): create queues, subscriptions | Broker console: verify fan-out, queue settings | Verify: partition key config via MCP? |
| Agents | Generate YAML, shell out to `sam` CLI | AM desktop: workflow visualizer, approval card | No Agent Mesh MCP — must use CLI. RBAC thresholds = custom tool logic. |
| Evals | Generate eval YAML, `sam eval` via CLI | AM Experiment Lab: visual model comparison | No MCP path for evals either |
| Skill | Write `.claude/skills/agent-mesh/SKILL.md` | — | Fills the missing Agent Mesh skill gap |

### Gaps identified (feedback for Solace)

1. **RBAC-scoped approvals (real gap):** RBAC controls tool access, not who can approve HITL
   actions or value thresholds. Custom logic needed for enterprise approval chains.

2. **HITL in workflows (documentation gap):** `type: tool` nodes bypass HITL; `type: agent`
   nodes are the answer. The community post could be clearer about this pattern.

3. **Broker provisioning (minor):** Creating a broker service requires the Cloud console.
   No MCP/CLI path. One-time setup, low impact.

4. **Approval timeout UX:** Default 45-min auto-deny. System prompts need "user rejected"
   guidance to prevent agent misinterpretation.

5. **No Agent Mesh MCP server:** Broker and Event Portal have MCP servers, but Agent Mesh
   does not. All agent/workflow/eval interaction is CLI (`sam`) only. This means Claude Code
   can't directly create agents, trigger workflows, or run evals via MCP — it must shell out
   to `sam`. An Agent Mesh MCP server would complete the harness-native experience.

6. **No Agent Mesh skill for Claude Code:** The existing agent-plugins have skills for
   messaging app development (JCSMP, Python) and topic best practices, but nothing for
   building Agent Mesh agents, workflows, A2A proxies, or evals. Our T61 fills this gap.

7. **HITL requires interactive session (architectural constraint):** Event mesh entrypoint-triggered
   workflows run as `system:default` with no user session. HITL approval cards have nowhere to
   appear. The tool executes without gating. For event-driven + HITL, you need a human-facing
   entrypoint (Slack, Teams, webhook with UI). This isn't a bug — it's by design (background
   tasks can't pause for human input). But it means the demo must trigger HITL via desktop app
   chat, not via the event entrypoint.

8. **No native SDD loop (opportunity):** Agent Mesh has strong building blocks (`sam eval`,
   `sam config plan/apply`, HITL, workflows) but no integrated spec-driven development cycle.
   Today we manually stitch spec → plan → tasks → implement → eval gate using Claude Code
   as the harness. A native SDD flow in Agent Mesh could look like:

   ```mermaid
   flowchart LR
       S[spec.yaml<br/>events, agents,<br/>behaviors] -->|generate| C[Config + code<br/>scaffolding]
       C -->|validate| V[sam validate<br/>config matches spec]
       V -->|test| E[sam eval<br/>behavior matches spec]
       E -->|gate| D[sam deploy<br/>blocked until eval passes]
       D -->|monitor| M[Conformance drift<br/>detection in prod]
       M -.->|feedback| S

       style S fill:#3498db,color:#fff
       style V fill:#f39c12,color:#fff
       style E fill:#e74c3c,color:#fff
       style D fill:#27ae60,color:#fff
   ```

   **What exists today:**
   - `sam eval` — eval gate (strong)
   - `sam config plan/apply` — infra as code (good)
   - Agent/workflow YAML — declarative config (good)

   **What's missing:**
   - **Spec format:** no standard `spec.yaml` that declares expected agent behaviors, event
     contracts, and success criteria in one place
   - **Validate step:** no `sam validate` that checks "does the implementation match the spec?"
     (e.g. does the workflow subscribe to the right topics? do agent tools match the declared
     contract?)
   - **Conformance tracking:** no dashboard showing which spec criteria pass/fail across the
     full lifecycle (design → build → test → prod)
   - **Scaffolding from spec:** `sam` can't generate agent/workflow config from a spec today;
     Claude Code fills this role, but it's not repeatable without the harness

   **Why this matters for Solace:** customers building governed agent systems need the full
   loop — not just eval, but spec → validate → eval → deploy → drift-detect. This is the
   difference between "AI that works in a demo" and "AI that stays correct in production."
   An SDD-native Agent Mesh would be a strong differentiator vs. LangGraph/CrewAI/Bedrock
   which have no governance loop at all.

## Validated tooling (Nov 2026)

| Tool | Status | Notes |
|------|--------|-------|
| Broker MCP (SolaceProducts/solace-broker-mcp) | GA | 60 tools (32 read, 28 write). Write tools need `enable_write_tools: true`. Can create/delete queues, subscriptions. |
| Event Portal MCP (SolaceProducts/solace-platform-mcp) | EA | CRUD for domains, apps, events, schemas. **Can export AsyncAPI.** |
| Agent skills for Claude Code (SolaceProducts/agent-plugins) | GA | 3 skills: `solace-application-development` (JCSMP + Python), `solace-topic-best-practices`, `solace-messaging-feedback`. **Messaging only — no Agent Mesh skill.** |
| Agent Mesh MCP server | **Does not exist** | All `sam` interaction is CLI. No MCP path for agents/workflows/evals. |
| Agent Mesh CLI (`sam`) | GA | Build, test, deploy, eval. Go runtime (3rd gen). |

## Open questions — answered during build

| Question | Answer | Phase |
|----------|--------|-------|
| Which Agent Mesh features are Enterprise-only? | RBAC is Enterprise. Evals, token tracking, workflows available in Community/desktop. | P0 |
| Does the Go runtime use the same YAML config? | Yes — `sam config schema show <kind>` documents all fields. Desktop app v2.588.1. | P4 |
| Event-triggered workflow config? | Event mesh entrypoint: `existingQueueName` + `targetWorkflowName` + `inputExpression`. Requires `input_schema` on workflow. | P4 |
| Partitioned queue on free tier? | Yes — `partitionCount: 3` works on developer tier. 3 partition queues auto-created. | P3 |
| Broker MCP partition key config? | Yes — `create-queue` tool accepts `partitionCount` in `queueConfig`. | P3 |
| A2A proxy: YAML or UI? | **REST API or UI only** — not a declarative config kind. | P4 |

## Open questions — now answered (all 3 researched)

### Q1: Enterprise-only features?
**Answer:** Budgets and evals are available in the desktop/Community edition.
- **Budgets:** Desktop has the Agent Mesh budget (deployment-wide limit) but NOT user budgets.
  One budget applies to the single desktop user. Can set limit and alert threshold.
- **Evals:** `sam eval run`, Experiment Lab, datasets, evaluators all available.
  Workflow evaluation is Early Access but available in desktop.
- **RBAC:** Enterprise-only (confirmed earlier).

### Q2: Can `sam eval` test workflow paths?
**Answer: Yes — workflow evaluation is an Early Access feature.**
- Experiment config: `targetWorkflow: stockout-firefighter` (instead of `targetAgent`)
- Evaluators can grade: workflow output, route taken (which branch of switch), per-node I/O
- **Trajectory** logged: each node's type, status, input/output, tools called, branch selected
- Built-in evaluators: `Workflow Path` (checks route), `Output Facts` (checks output)
- Can compare models: `models` field runs the workflow on different LLMs side-by-side
- Dataset examples use `inputData` (structured JSON matching `input_schema`) not just prompts
- **Limit:** input files not supported, only `inputData`

### Q3: How does HITL work in workflow evals?
**Answer: HITL nodes fail immediately during eval runs — by design.**
- "A node that asks a person for input cannot get an answer during a run, so Agent Mesh
  fails the node immediately instead of waiting until the run reaches its time limit."
- If workflow stops on failure: trial ends as "Run stopped at approval step"
- If `fail_fast: false`: workflow continues, trial graded as partial failure
- **Implication for us:** Our eval dataset should test the HIGH path without real HITL.
  Options:
  1. Keep `submit_transfer` stubbed (always returns approved) — eval tests the full path
  2. Set `fail_fast: false` on the workflow — eval captures partial results before HITL
  3. Test approval logic separately via agent-level eval on the ApprovalAgent

**Recommended approach:** Keep tools stubbed for eval (option 1). The eval tests that
the workflow routes correctly and produces the right output. Real HITL is a manual demo
step, not an automated test. The approval-router logic (cost threshold, role check) is
tested via agent-level eval on the ApprovalAgent separately.