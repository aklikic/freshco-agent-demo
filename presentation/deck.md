# AI-Driven Development for Event-Driven AI Agents

> From idea to production-grade governed agents — in one session.

---

## Slide 1: Title

**AI-Driven Development for Event-Driven AI Agents**

Rapid delivery. Controlled outcomes. Enterprise resilience.
Democratizing event-driven and agentic AI.

*[Your name] — [Event name, date]*

> Speaker notes: This talk is about a new way of working. Not "we built a cool demo"
> but "AI changes how we build AI systems — faster, safer, and accessible to more teams."

---

## Slide 2: The Old Way vs The New Way

| | Old way | New way |
|---|---------|---------|
| **Design** | Weeks of architecture docs, meetings, reviews | Event Storming → spec in minutes, harness generates plan + tasks |
| **Build** | Manual coding, config guessing, trial-and-error | AI harness generates correct config from skill grounding |
| **Test** | Manual QA, hope it works | Eval gates with success criteria — 5/5 pass before deploy |
| **Deploy** | Separate infra team, re-architecture for production | Same config locally = production on Solace Cloud |
| **Govern** | Bolt-on auditing after the fact | HITL approval, token budgets, RBAC — governed from day 1 |

**Result: what took weeks now takes hours. With better quality.**

> Speaker notes: This isn't theoretical. We built a complete event-driven agent solution —
> from business problem to 5/5 eval pass — in a single session. Let me show you how.

---

## Slide 3: The Business Problem

**Late trucks → empty shelves → lost revenue**

A grocery chain loses sales when delivery trucks arrive late.
Today: someone notices hours later, calls around, manually arranges a transfer.

**What if the system responded in 30 seconds instead of 3 hours?**

```mermaid
flowchart LR
    A[Truck delayed] -->|event| B[Detect in seconds]
    B --> C[Assess impact]
    C --> D{Severity?}
    D -->|low| E[Log only]
    D -->|high| F[Propose transfer]
    F --> G[Human approves]
    G --> H[Execute]

    style A fill:#e74c3c,color:#fff
    style H fill:#27ae60,color:#fff
    style G fill:#f39c12,color:#fff
```

> Speaker notes: The scenario is fictional (FreshCo grocery). The pattern is universal:
> any event that needs fast, governed, automated response.

---

## Slide 4: Speed of Delivery — Spec to Working System

**The AI harness drives the entire build, grounded by domain knowledge.**

```mermaid
flowchart LR
    S["Describe your<br/>use case"] --> SP[Spec<br/>events, agents,<br/>criteria]
    SP -->|🔒| PL[Plan<br/>architecture,<br/>decisions]
    PL -->|🔒| TK[Tasks<br/>ordered,<br/>phased]
    TK -->|🔒| BD[Build<br/>infra, agents,<br/>workflow]
    BD -->|🔒| EV[Eval<br/>5/5 pass]

    style S fill:#3498db,color:#fff
    style EV fill:#27ae60,color:#fff
```

🔒 = human gate — the harness stops and asks before proceeding.

**What the harness does (~90%):**
- Designs events in Event Portal (MCP)
- Creates queues + subscriptions on the broker (MCP)
- Generates agent YAML, workflow DAG, Python tools
- Deploys with `sam config apply`
- Runs evals with `sam eval`

**What you do (~10%):**
- Describe the use case
- Review and approve at each gate
- Create Solace Cloud account (once)

> Speaker notes: The key insight — the AI doesn't just write code. It drives the
> entire lifecycle: spec → plan → tasks → build → test → eval. With human oversight
> at every critical transition.

---

## Slide 5: Controlling Outcomes — Eval Gates and Success Criteria

**Every AI decision is verified against the spec.**

```mermaid
flowchart TD
    SC[38 Success Criteria<br/>functional + agent + integration<br/>+ governance + eval] --> EV[sam eval run]
    EV --> R{Pass?}
    R -->|5/5 excellent| D[Deploy with confidence]
    R -->|fail| F[Debug + fix + re-eval]
    F --> EV

    style SC fill:#3498db,color:#fff
    style D fill:#27ae60,color:#fff
    style F fill:#e74c3c,color:#fff
```

**What we verify:**
- Did the agent identify the right at-risk SKUs? (response match)
- Did it classify severity correctly? (all 3 paths tested)
- Is the transfer proposal feasible? (source store has surplus)
- Was every decision audited? (audit queue captures all events)

**Eval as CI gate:** break a prompt → eval fails → blocked before production.
Fix it → eval passes → safe to deploy.

> Speaker notes: This is not "hope the LLM does the right thing." This is
> spec-driven verification. The success criteria come from the spec, the eval
> dataset tests them, and the gate blocks bad changes. Drift detection, not drift hope.

---

## Slide 6: Enterprise Resilience — Governed by Default

**Not bolted on. Built in from the first line of config.**

| Concern | How it's handled |
|---------|-----------------|
| **Human approval** | HITL per tool — approval card in desktop app, CLI testing with `--hil-approve/deny` |
| **Role-based authority** | Store manager ≤ €500, regional manager unlimited (custom approval-router) |
| **Resilience** | Partitioned queues (ordering per store), DMQ (poison messages), TTL (stale proposals expire) |
| **Idempotency** | WMS deduplicates on transferId — replay same event, no duplicate transfer |
| **Error handling** | Agent retry with backoff → schema validation retry → on_exit handler → broker redelivery → DMQ |
| **Audit** | Every event in audit queue (`>` subscription), every agent decision in Activities |
| **Eval regression** | `sam eval run` as CI gate — blocks deployment on quality regression |

> Speaker notes: Every one of these was configured in YAML and tested.
> Not a roadmap feature — working today.

---

## Slide 7: Live Demo — From Event to Action

### Beat 1: The event (1 min)
Truck simulator publishes `ShipmentDelayed` over MQTT. Fan-out to 3 queues.

### Beat 2: Agents assess + propose (2 min)
ImpactAgent: milk and bread at risk (perishable, projected stock below reorder point).
Severity = high. ReplenishmentAgent: transfer from store 017, €44, 25 min.

### Beat 3: Human approves (1 min)
Approval card in desktop app. Click approve → TransferRequested published.
Click deny → TransferDenied, no WMS action.

### Beat 4: Eval gate (2 min)
`sam eval run` → 5/5 pass, 100% excellent.
Break a prompt → eval fails. Fix → passes. Regression blocked.

> Speaker notes: 6 minutes total. Have fallback branches ready.
> The audience should feel: "this is fast, this is governed, this works."

---

## Slide 8: Day 2 — Local to Production, Zero Re-architecture

**What you build locally IS production-ready.**

```mermaid
flowchart LR
    subgraph Dev["Development"]
        L[Desktop app +<br/>local/cloud broker]
        C[sam config apply]
    end

    subgraph Prod["Production (same config)"]
        K[Kubernetes<br/>Agent Mesh]
        B[Solace Cloud<br/>multi-region HA]
        G[Governance<br/>RBAC, budgets, audit]
    end

    C -->|same YAML| K
    L -->|same queues| B

    style Dev fill:#3498db,color:#fff
    style Prod fill:#27ae60,color:#fff
```

- **Same `sam config apply`** — no re-architecture for production
- **Multi-region HA** — Event Mesh replicates across regions. Topic taxonomy enables regional routing
- **Built-in governance** — RBAC, token budgets, audit trail scale with the platform
- **Almost zero ops** — Solace manages broker infrastructure, STR runs tools, platform scales agents

**The demo IS the production deployment.**

> Speaker notes: This is the platform advantage. LangGraph gives you a framework —
> you still need to figure out deployment, scaling, HA, monitoring.
> Solace gives you the platform. What runs on your laptop runs in production.

---

## Slide 9: Democratizing Event-Driven + Agentic AI

**Before: you needed expertise in messaging, event design, AND AI agents.**

**Now: describe your use case, the harness builds it.**

```mermaid
flowchart TD
    subgraph Before["Before: specialist knowledge required"]
        E1[Event-driven<br/>architecture] --> X[Months of<br/>development]
        E2[AI agent<br/>frameworks] --> X
        E3[DevOps +<br/>infrastructure] --> X
    end

    subgraph After["After: skill-driven harness"]
        U[Business user<br/>describes problem] --> S[Skill provides<br/>domain knowledge]
        S --> H[Harness builds<br/>spec → plan → agents → eval]
        H --> P[Production-ready<br/>in hours]
    end

    style X fill:#e74c3c,color:#fff
    style P fill:#27ae60,color:#fff
```

**The reusable skill:**
- 21 files — copy to any project, start building
- 13 reference files covering every Agent Mesh pattern
- Constitution with rules from real build failures
- SDD workflow with human gates
- Config templates for instant project scaffolding

**Anyone with the skill can build governed, event-driven AI agents.**

> Speaker notes: This is the real transformation. Not just "we built a demo faster."
> We created a reusable process that any team can follow. The skill encodes the
> expertise so you don't need to be an expert.

---

## Slide 10: Key Takeaways

1. **Speed** — from business problem to working governed agents in hours, not weeks.
   AI harness drives ~90% of the work. Humans review at gates.

2. **Control** — 38 success criteria, eval gates, regression blocking.
   Every AI decision verified against the spec. Not hope — verification.

3. **Resilience** — HITL, partitioned queues, DMQ, retry chains, audit.
   Enterprise-grade from day 1, not bolted on later.

4. **Production-ready** — same config locally and in production.
   Multi-region HA on Solace Cloud. Almost zero ops.

5. **Democratized** — the skill encodes the expertise. Any team can build
   event-driven AI agents without being specialists in all three layers.

---

## Slide 11: Try It

**Repository:** github.com/aklikic/freshco-agent-demo

```
├── sdd/                    ← spec, plan, tasks (reference implementation)
├── .claude/skills/         ← reusable skill (copy this to start)
├── docs/                   ← methodology, getting started, DX feedback
├── mesh/                   ← Agent Mesh config (agents, workflow, tools)
├── presentation/           ← this deck + demo script
└── setup-log.md            ← build evidence (every command + finding)
```

**Three things in one repo:**
1. A working reference implementation you can run
2. A reusable skill that democratizes Agent Mesh development
3. Concrete DX feedback for the Solace ecosystem

*Questions?*
