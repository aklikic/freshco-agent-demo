# Demo Script

Rule: open with the business problem, not the architecture. Use fictional brand only.

## A. DevEx demo (~20 min) — "From business event to governed AI agents, without leaving Claude Code"

| # | Beat | Prompt / action | What it proves | Fallback branch |
|---|------|-----------------|----------------|-----------------|
| 1 | Spec first | "Here's the Event Storming output (show sdd/spec.md section 4). Now design these events in Event Portal." | Event Storming → Event Portal MCP = spec-driven dev | step-1-spec |
| 2 | Grounded codegen | "Implement the truck simulator and WMS consumer from the AsyncAPI spec" | Solace messaging skills ground MQTT/SMF code gen | step-2-codegen |
| 3 | Infra by prompt | "Create a partitioned queue keyed by storeId on store/transfer/>, DMQ, 10-min TTL" → approve | Broker MCP + human review of changes | step-3-infra |
| 4 | Agents as code | "Create the impact agent, severity decision and workflow; connect the event mesh entrypoint" | Agent Mesh declarative config, event-driven trigger, error handling | step-4-agents |
| 5 | Eval gate | Change a prompt → `sam eval run` fails → fix → 5/5 pass, 100% excellent | Regression blocked before production | step-5-evals |
| 6 | Run it | Fire a truck delay → workflow runs → approval card → transfer | Full E2E flow (see B) | main |

Non-technical audience: do beats 1, 3, 5, 6 only.

### Git as part of the workflow (mention, don't show)
Each phase is committed to its own branch — the same way you'd work in a real project.
If asked: "yes, every step is version-controlled and the eval gate blocks merge if an
agent regresses." Don't switch branches or show git commands on stage.

### Harness vs Console talking points (weave into DevEx demo)
- **Claude Code (harness):** event design, code generation, queue creation, agent/workflow YAML, evals — all without leaving the terminal
- **Solace consoles (show briefly):** Event Portal for visual event catalog, Broker console to verify fan-out, Agent Mesh desktop for approval card + workflow visualizer
- **Gap to call out:** RBAC threshold logic (store mgr ≤ €500) is custom — Agent Mesh RBAC controls tool access, not approval authority. Honest about what's built-in vs. what we added.
- **Tools are stubbed** — STR sandbox can't access host filesystem. For production: use SQL connector or K8s STR with `execute_sql_query`.

## B. Business demo (~10 min)

1. **Problem (1 min):** late trucks → empty shelves → lost sales. Today: someone notices hours later.
2. **Event (1 min):** truck simulator publishes a delay over MQTT. Show the topic hierarchy.
3. **Fan-out (1 min):** same event in 3 queues — store ops, analytics, audit. Show queue depths in Broker console.
4. **Agents work (2 min):** impact agent finds at-risk SKUs (milk, bread); decision = high (perishable);
   replenishment agent proposes transfer from store 017 (€44, 25 min).
   _If asked about other paths: low = log only, medium = auto-approve. Show the workflow DAG in Activities._
5. **Human approves (1 min):** trigger the workflow from the **desktop app chat** (not the event
   entrypoint) so the HITL approval card appears in the conversation.
   Show approve → TransferRequested published. Show deny → TransferDenied, no WMS action.
   _Talking point: HITL requires an interactive session. For production: Slack/Teams entrypoint._
6. **Action (1 min):** TransferRequested on partitioned queue → WMS consumes. Show deduplication.
7. **Resilience (1 min):** kill the WMS consumer mid-flow → restart → message redelivered, none lost.
8. **Governance (1 min):** token usage per agent in Activities. Eval: 5/5 pass, 100% excellent.
9. **Close:** shelves stay full, a manager approved in 30 seconds, every AI decision is audited,
   costed and tested.

## Deliverables to leave behind
- **Working reference implementation** — full codebase with git branches per phase
- **Reusable Agent Mesh skill** (`.claude/skills/agent-mesh/`) — 21 files, copy and start building
- **DX feedback** (`docs/solace-dx-feedback.md`) — 14 friction points with workarounds and suggestions
- **SDD methodology** (`docs/sdd-methodology.md`) — the process, constitution, path to domain extension
- **Build evidence** (`setup-log.md`) — every command, error, fix from the build

## Rehearsal checklist
- [ ] Broker MCP server running (`CONFIG_FILE=./broker-mcp-config.yaml ~/go/bin/server`)
- [ ] Agent Mesh desktop app running (agents + workflow deployed)
- [ ] Event mesh entrypoint connected (check Activities for entrypoint binding)
- [ ] All tokens valid (EP MCP + REST API)
- [ ] LLM quotas OK (Gemini API)
- [ ] `python3 simulator/truck_delay.py` publishes successfully
- [ ] `sam eval run stockout-regression` passes (5/5)
- [ ] Backup videos on laptop (offline)
- [ ] Font size large; terminal and desktop app windows pre-arranged
- [ ] Fallback branches tested: `git checkout step-N-*` + demo resumes
