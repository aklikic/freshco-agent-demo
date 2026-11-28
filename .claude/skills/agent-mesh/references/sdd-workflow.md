# SDD Workflow with Human Gates

## The harness-driven development flow

```mermaid
flowchart TD
    START([User: describe use case]) --> SPEC

    subgraph SPEC["Phase: Specify"]
        S1[Generate spec.md from template]
        S1 --> S2[Event Storming diagram]
        S2 --> S3[Events + schemas + agents + tools]
        S3 --> S4[Success criteria]
    end

    SPEC --> GATE1{{"🔒 HUMAN GATE: Review spec"}}
    GATE1 -->|approved| PLAN

    subgraph PLAN["Phase: Plan"]
        P1[Map spec to Solace capabilities]
        P1 --> P2[Architecture diagram]
        P2 --> P3[Design decisions]
        P3 --> P4[Gap tracker]
    end

    PLAN --> GATE2{{"🔒 HUMAN GATE: Review plan"}}
    GATE2 -->|approved| TASKS

    subgraph TASKS["Phase: Tasks"]
        T1[Generate dependency-ordered tasks]
        T1 --> T2[Exit criteria per task]
    end

    TASKS --> GATE3{{"🔒 HUMAN GATE: Review tasks"}}
    GATE3 -->|approved| BUILD

    subgraph BUILD["Phase: Build (per phase)"]
        B0[Setup: install, configure, verify]
        B0 --> B1[Event design via EP MCP]
        B1 --> B2[Code from spec]
        B2 --> GATE4{{"🔒 HUMAN GATE: Approve infra changes"}}
        GATE4 --> B3[Infrastructure via Broker MCP]
        B3 --> B4[Agents + workflow + toolsets]
        B4 --> B5[Entrypoint]
        B5 --> B6[sam config plan → review → apply]
    end

    BUILD --> TEST

    subgraph TEST["Phase: Test + Eval"]
        E1[Testing pyramid]
        E1 --> E2[HITL approve/deny test]
        E2 --> E3[Eval: dataset + evaluator + experiment]
        E3 --> E4[sam eval run]
    end

    TEST --> GATE5{{"🔒 HUMAN GATE: Review eval results"}}
    GATE5 -->|pass| DONE([Ready for demo])
    GATE5 -->|fail| BUILD

    style GATE1 fill:#f39c12,color:#fff
    style GATE2 fill:#f39c12,color:#fff
    style GATE3 fill:#f39c12,color:#fff
    style GATE4 fill:#f39c12,color:#fff
    style GATE5 fill:#f39c12,color:#fff
    style DONE fill:#27ae60,color:#fff
```

## Human gates — when to stop and ask

The harness MUST stop and present work for human review at these gates.
Do NOT proceed past a gate without explicit approval.

**The human decides what to defer, not the harness:**
- Never defer, skip, or deprioritize a task, criterion, or phase without asking at a gate.
- Never silently work around a blocker — stop and explain the problem.
- Never mark something as "done later" or "out of scope" without human approval.
- If the harness encounters something it can't do, present it at the next gate with options.

### Ad-hoc gate: complexity or repeated failure

If a task takes more than 2-3 attempts, requires a non-obvious workaround, or the harness
is unsure how to proceed, **trigger an ad-hoc human gate**. Present:

1. **What was attempted** — the approaches tried and why each failed
2. **Root cause** — what's blocking progress (platform limitation, missing info, ambiguity)
3. **Options** (2-3) — each with trade-offs, e.g.:
   - Option A: workaround X (fast, but adds tech debt)
   - Option B: alternative approach Y (cleaner, but more work)
   - Option C: defer and document as a gap

The human picks the path. Do not loop on a failing approach — escalate early.

### Gate 1: Spec review
**When:** after generating `sdd/spec.md`
**Present to human:**
- Event Storming diagram (Mermaid) — are the events right?
- Agent list with tools — do the agents make sense?
- Success criteria — are we testing the right things?
**Ask:** "Does this spec match your use case? Any events, agents, or criteria to add/change?"

### Gate 2: Plan review
**When:** after generating `sdd/plan.md`
**Present to human:**
- Architecture diagram (Mermaid) — is the topology right?
- Design decisions — do you agree with each choice?
- Gap tracker — any concerns about the gaps?
**Ask:** "Does this plan look right? Any design decisions to change?"

### Gate 3: Task review
**When:** after generating `sdd/tasks.md`
**Present to human:**
- Task dependency graph (Mermaid)
- Phase structure and exit criteria
**Ask:** "Are the phases and priorities right? Ready to start building?"

### Gate 4: Infrastructure changes
**When:** before creating/modifying broker queues, subscriptions, or Event Portal objects
**Present to human:**
- What will be created/changed (from `sam config plan` or Broker MCP proposal)
- Impact: new queues, subscriptions, topic patterns
**Ask:** "These are the broker changes. Approve?"
**Rule:** NEVER create or delete queues without human approval.

### Gate 5: Eval results
**When:** after `sam eval run` completes
**Present to human:**
- Pass/fail per test case
- Overall pass rate
- Any failures with root cause analysis
**Ask:** "Eval shows X/Y pass. The failures are because [reason]. Fix and re-run, or accept?"

## Visualization rules

**Always use Mermaid charts for visualizations:**
- Event Storming: `flowchart LR` with colored nodes (orange events, blue commands, yellow actors, green read models)
- Architecture: `flowchart TD` with subgraphs for each layer (ingress, broker, agents, consumers)
- Workflow DAG: `flowchart TD` with node types labeled (agent, switch, tool)
- Task dependencies: `flowchart TD` with phases as subgraphs
- Sequence diagrams: `sequenceDiagram` with all participants and alt paths
- Color Solace components distinctly from external dependencies
- Add numbering on flow lines to show sequence

## Git checkpoint rules (if git is enabled)

**Ask the user during setup:** "Are you using git? Do you want branch checkpoints per phase?"

If yes, after each gate approval:
```bash
git add -A && git commit -m "Phase N: [description]"
git push && git branch step-N-name
```

This enables demo fallbacks: if a live step goes sideways, `git checkout step-N-name`.
If the user is not using git, skip all git operations.