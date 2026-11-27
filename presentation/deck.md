# Harness-Driven Development for Event-Driven AI Agents

> Building governed AI agent solutions on Solace — from spec to eval in one session.

---

## Slide 1: Title

**Harness-Driven Development for Event-Driven AI Agents**

Building governed AI agent solutions with spec-driven development,
Solace Agent Mesh, and Claude Code.

*[Your name] — [Event name, date]*

> Speaker notes: This is about how we built a complete event-driven AI agent
> solution using an AI coding assistant as the harness — not just for code generation,
> but for the entire lifecycle: spec, architecture, infrastructure, agents, testing, evaluation.

---

## Slide 2: The Problem

**Late trucks → empty shelves → lost revenue**

A grocery chain loses sales when delivery trucks arrive late. Today: a store manager
notices hours later, calls around, manually arranges a transfer. Slow, inconsistent, unaudited.

**What if the system detected the delay in seconds, identified which products will
run out, proposed a fix, got human approval, and executed — automatically?**

> Speaker notes: This is a real retail pattern. The scenario is fictional (FreshCo),
> but the problem is universal. Any event that needs fast, governed, automated response.

---

## Slide 3: The Solution (Architecture)

```mermaid
flowchart TD
    subgraph Trigger
        SIM[Truck Simulator<br/>MQTT]
    end
    subgraph Broker["Solace Event Broker"]
        Q1[q.storeops.delays]
        Q2[q.analytics.delays]
        Q3[q.audit.all]
    end
    subgraph Agents["Solace Agent Mesh"]
        IA[ImpactAgent<br/>Which SKUs at risk?]
        DN{Severity?}
        RA[ReplenishmentAgent<br/>Find source store]
        AA[ApprovalAgent<br/>Human approval]
    end
    subgraph Action
        WMS[WMS Consumer]
    end

    SIM -->|1. event| Q1
    SIM -->|1. fan-out| Q2
    SIM -->|1. fan-out| Q3
    Q1 -->|2.| IA
    IA -->|3.| DN
    DN -->|high| RA
    RA -->|4.| AA
    AA -->|5. approved| WMS

    style SIM fill:#3498db,color:#fff
    style AA fill:#f39c12,color:#fff
    style WMS fill:#27ae60,color:#fff
```

**One event → three subscribers → agent workflow → human approval → action.**
All in under 60 seconds.

> Speaker notes: Point out: multi-protocol (MQTT in, SMF internal), fan-out to 3 queues,
> deterministic workflow (not LLM orchestrator), HITL gate, partitioned queue for ordering.

---

## Slide 4: The Approach — Spec-Driven Development

**We didn't start coding. We started with a spec.**

```mermaid
flowchart LR
    S[Spec] -->|🔒 gate| P[Plan]
    P -->|🔒 gate| T[Tasks]
    T -->|🔒 gate| B[Build]
    B -->|🔒 gate| E[Eval]
    E -->|pass?| D{Done}
    E -->|fail| B

    style S fill:#3498db,color:#fff
    style E fill:#e74c3c,color:#fff
    style D fill:#27ae60,color:#fff
```

- **Event Storming** → discovers events, commands, actors
- **Spec** → defines contracts, schemas, success criteria
- **Plan** → maps to Solace capabilities
- **Tasks** → dependency-ordered, with exit criteria
- **Human gates** at every transition — the harness stops and asks

> Speaker notes: The AI harness (Claude Code) drives each phase, grounded by a skill
> with Solace-specific patterns. It doesn't guess — it follows proven rules.

---

## Slide 5: The Harness in Action

**~90% harness-driven. The human reviews, approves, and verifies.**

| What | How |
|------|-----|
| Event design | Event Portal MCP → Claude Code creates events, schemas, apps |
| Queue infrastructure | Broker MCP → Claude Code creates queues, subscriptions |
| Agent + workflow YAML | Skill grounding → correct config on first deploy |
| Toolset scaffolding | `sam toolset init` → Python tool in sam-tool-sdk |
| HITL wiring | Skill knows the gotchas → approval card works |
| Evaluation | `sam eval run` → 5/5 pass, 100% excellent |

**Three Solace layers, three tools, one harness:**
- Event infrastructure → Broker MCP (54 tools)
- Event design → Event Portal MCP
- Agentic → sam CLI (via skill grounding)

> Speaker notes: This is live — show the actual MCP tools in Claude Code, the
> `sam config apply` output, the eval results.

---

## Slide 6: Live Demo

### Beat 1: Event Storming → Event Portal (2 min)
Show the spec's Event Storming diagram. Create events in Event Portal via MCP.

### Beat 2: Infrastructure by Prompt (2 min)
"Create a partitioned queue keyed by storeId with DMQ and 10-min TTL" → approve.

### Beat 3: Agents + Workflow (3 min)
Show the agent YAML, workflow DAG. `sam config apply` → deployed.

### Beat 4: Fire the Event (2 min)
Truck simulator publishes → workflow runs → approval card appears.

### Beat 5: Human Approves (1 min)
Click approve in desktop app. TransferRequested published. WMS consumes.

### Beat 6: Eval Gate (2 min)
`sam eval run` → 5/5 pass. Break a prompt → eval fails. Fix → passes.

> Speaker notes: Have fallback branches ready. If a live step fails,
> `git checkout step-N` and continue. Total: ~12 min.

---

## Slide 7: What We Found (DX Feedback)

**What works brilliantly:**
- Broker MCP + EP MCP = infrastructure by prompt
- sam eval = regression testing for AI agents
- HITL = built-in approval cards with per-tool gating
- 30 built-in skills inside the desktop app

**What needs work:**
- Token invalidation (org-level session exclusivity) — 4+ regenerations
- STR sandbox blocks host filesystem in desktop app
- HITL config leaks across agents sharing toolsets
- No Agent Mesh MCP server (Broker has 54 tools, Agent Mesh has zero)
- Built-in skills locked in desktop — not available to Claude Code/Cursor

> Speaker notes: Be honest. Credibility > hype. Show the setup-log.md
> with real error messages and workarounds.

---

## Slide 8: The Reusable Skill

**Copy one directory. Start building.**

```bash
cp -r .claude/skills/agent-mesh your-project/.claude/skills/
claude
"I want to build an event-driven agent solution for order processing."
```

21 files: 13 references + constitution + SDD workflow + doc templates + config templates.

**60% unique content** not in Agent Mesh's built-in skills.
**Modular** — works standalone or as domain blocks for any SDD framework.

> Speaker notes: This is the deliverable. Anyone in the audience can clone
> the repo and start building their own use case in 10 minutes.

---

## Slide 9: Day 2 — Local to Production in Minutes

**What you build locally IS production-ready.**

```mermaid
flowchart LR
    subgraph Local["Local (what we just built)"]
        D[Desktop app<br/>embedded broker]
        S[sam config apply]
    end

    subgraph Production["Production (same config, zero rework)"]
        K[Kubernetes<br/>Agent Mesh]
        B[Solace Cloud broker<br/>multi-region HA]
        M[Monitoring<br/>budgets, RBAC]
    end

    S -->|same YAML| K
    D -->|same queues| B

    style Local fill:#3498db,color:#fff
    style Production fill:#27ae60,color:#fff
```

- **Same `sam config apply`** — the declarative config you wrote locally deploys to K8s
- **Same queues + topics** — Solace Cloud broker scales from dev to production
- **Multi-region HA** — Event Mesh + DMR replicates across regions. Topic taxonomy `{country}` level enables regional routing
- **Built-in governance** — RBAC, token budgets, audit trail, evals as CI gate
- **Almost zero ops** — Solace manages the broker, STR runs your tools, platform scales agents

**No re-architecture. No "works on my machine." The demo IS the production deployment.**

> Speaker notes: This is the Solace platform advantage over LangGraph/CrewAI — they give
> you a framework, you still need to figure out deployment, scaling, HA, monitoring.
> Solace gives you the platform. What runs on your laptop runs in production.

---

## Slide 10: Key Takeaways

1. **Spec-driven, not prompt-driven** — Event Storming → spec → plan → build → eval.
   The AI harness follows the spec, not ad-hoc prompts.

2. **Three Solace layers, one harness** — Broker MCP + EP MCP + sam CLI,
   all orchestrated by Claude Code with skill grounding.

3. **Governed by default** — HITL approval, eval regression gate, deterministic
   workflow. Every AI decision is audited, costed, and tested.

4. **Local = production** — same config, same broker, same agents. Deploy to
   Solace Cloud with multi-region HA and zero re-architecture.

5. **Reusable** — the skill, constitution, and methodology transfer to any
   Solace use case.

---

## Slide 11: Try It

**Repository:** github.com/aklikic/freshco-agent-demo

```
├── sdd/                    ← spec, plan, tasks (reference implementation)
├── .claude/skills/         ← reusable skill (copy this)
├── docs/                   ← methodology, getting started, DX feedback
├── mesh/                   ← Agent Mesh config (agents, workflow, tools)
└── presentation/           ← this deck + demo script
```

**Three things in one repo:**
1. A working reference implementation
2. A reusable SDD skill for Agent Mesh
3. Concrete DX feedback for Solace

*Questions?*
