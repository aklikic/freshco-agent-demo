# Demo scripts

Rule: open with the business problem, not the architecture. Use fictional brand only.

## A. DevEx demo (~20 min) — "From business event to governed AI agents, without leaving Claude Code"

| # | Beat | Prompt / action | What it proves | Fallback branch |
|---|------|-----------------|----------------|-----------------|
| 1 | Spec first | "Here's the Event Storming output (show spec.md section 4). Now design these events in Event Portal." | Event Storming → Event Portal MCP = spec-driven dev | step-1-spec |
| 2 | Grounded codegen | "Implement the truck simulator and WMS consumer from the AsyncAPI spec" | Solace messaging skills ground MQTT/SMF code gen on best practices | step-2-codegen |
| 3 | Infra by prompt | "Create a partitioned queue keyed by storeId on store/transfer/>, DMQ, 10-min TTL" → approve | Broker MCP + human review of changes | step-3-infra |
| 4 | Agents as code | "Create the impact agent, severity decision and workflow; connect the LangGraph agent via A2A" | Agent Mesh config, hub across frameworks, `type: agent` node for HITL | step-4-agents |
| 5 | Eval gate | Change a prompt → `sam eval` fails → agent fixes it | Regression blocked before production | step-5-evals |
| 6 | Run it | Fire a truck delay → approval → transfer | Short business flow (see B) | main |

Non-technical audience: do beats 1, 3, 5, 6 only.

### Git as part of the workflow (mention, don't show)
Each phase is committed to its own branch — the same way you'd work in a real project.
The eval CI gate (beat 5) runs on PR. If asked: "yes, every step is version-controlled
and the eval gate blocks merge if an agent regresses." Don't switch branches or show
git commands on stage — it's assumed, like saving a file.

### Harness vs Console talking points (weave into DevEx demo)
- **Claude Code (harness):** event design, code generation, queue creation, agent/workflow YAML, evals — all without leaving the terminal
- **Solace consoles (show briefly):** Event Portal for visual event catalog, Broker console to verify fan-out, Agent Mesh desktop for approval card + workflow visualizer + Experiment Lab
- **Gap to call out:** RBAC threshold logic (store mgr ≤ €500) is custom — Agent Mesh RBAC controls tool access, not approval authority. Honest about what's built-in vs. what we added.

## B. Business demo (~10 min)

1. **Problem (1 min):** late trucks → empty shelves → lost sales. Today: someone notices hours later.
2. **Event (1 min):** truck simulator publishes a delay over MQTT. Show the topic.
3. **Fan-out (1 min):** same event in 3 queues — store ops, analytics, audit.
4. **Agents work (2 min):** impact agent finds at-risk SKUs; decision = high (perishable items);
   LangGraph replenishment agent (via A2A) proposes transfer of 40 crates from store 017.
   _If asked about other paths: low = log only, medium = auto-approve (no human gate). Show the
   workflow DAG in AM desktop to illustrate all three branches._
5. **Human approves (1 min):** approval card appears in Agent Mesh desktop app (built-in HITL).
   Show RBAC: store manager blocked above €500 (custom approval-router logic), regional manager approves.
   _Talking point: tool-level HITL is built-in; value-based thresholds are custom logic on top._
6. **Action (1 min):** TransferRequested on partitioned queue → WMS consumes.
7. **Resilience (1 min):** kill the WMS consumer mid-flow → restart → message redelivered, none lost.
8. **Governance (2 min):** token usage per agent; Experiment Lab: frontier vs cheaper model scores.
9. **Close:** shelves stay full, a manager approved in 30 seconds, every AI decision is audited,
   costed and tested.

## Deliverables to leave behind
- **Working demo repo:** full codebase with git branches per phase (self-contained, can re-run)
- **Agent Mesh skill for Claude Code (T61):** prototype of `solace-agent-mesh-skills` — could be
  contributed to SolaceProducts/agent-plugins
- **SDD proposal (T62):** `docs/solace-sdd-proposal.md` — concrete product feedback: layered skill
  architecture, Agent Mesh MCP server, SDD lifecycle, competitive positioning
- **Gap tracker:** `docs/PLAN.md` "Gaps identified" section — real-world DX feedback from building
  the demo, not theoretical

## Rehearsal checklist
- [ ] Fresh broker state script (purge queues, reseed DB)
- [ ] All tokens valid; LLM quotas OK
- [ ] Backup videos on laptop (offline)
- [ ] Font size large; terminal and UI windows pre-arranged
