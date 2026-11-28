# Build Your Own Solace Use Case

> The skill drives the entire process. You describe your use case,
> the harness builds it — with human gates at every critical transition.
>
> For the methodology behind this process, see [sdd-methodology.md](sdd-methodology.md).
>
> **Prototype:** The skill and generated artifacts are a starting point, not production-ready
> output. All generated code, configs, and workflows require additional testing, error
> handling, and security review before production use.

## Getting started

Copy the skill, start Claude Code, type your prompt:

```bash
# 1. Copy the skill to your project
cp -r .claude/skills/agent-mesh /path/to/your-project/.claude/skills/

# 2. Start Claude Code in your project
cd /path/to/your-project
claude
```

```
# 3. Invoke the skill explicitly and describe your use case:
/solace-agent-mesh-development I want to build a solution for [your use case].
```

The `/solace-agent-mesh-development` prefix ensures the right skill is invoked — no
conflicts with other skills (Akka, etc.) that may share generic trigger words.
The skill detects no `sdd/spec.md` → starts the SDD flow → scaffolds from templates
→ asks clarifying questions → goes.

### Example prompt (FreshCo use case)

The more context you provide upfront, the fewer clarifying questions the harness needs to ask:

```
/solace-agent-mesh-development I want to build a solution for a grocery supply chain.

A delivery truck to a store is late. I need agents that:
- Detect which products will run out before the truck arrives
- Assess severity based on inventory and sales data
- Propose a store-to-store transfer from a nearby store
- Route through human approval with role-based thresholds
  (store manager ≤ €500, regional manager above)
- Execute the transfer via a downstream WMS system

The solution should handle multiple severity paths (low = log only,
medium = auto-approve, high = human approval), fan-out the delay event
to operations, analytics, and audit consumers, and be resilient with
partitioned queues, dead-letter, and deduplication.
```

The skill detects no `sdd/spec.md` → starts the SDD flow → scaffolds from templates → goes.

## What to prepare

The more context you provide upfront, the better the generated spec. The harness will ask
clarifying questions for anything missing, but providing these inputs saves iterations:

| Input | Example (FreshCo demo) |
|-------|----------------------|
| **Trigger event** | Delivery truck to store 042 is 3 hours late |
| **Business problem** | Perishable products will stock out before the truck arrives |
| **Decision logic** | Check inventory levels + sales rates → which SKUs run out first? |
| **Action** | Propose a store-to-store transfer from the nearest store with surplus |
| **Approval** | Store manager approves ≤ €500, regional manager above that |
| **Downstream systems** | WMS receives transfer command, executes pick-and-ship |
| **Data sources** | Inventory DB, sales rate history, store directory |
| **Severity / routing** | Low (no risk) → log only; medium → auto-approve; high → human approval |
| **Resilience** | Partitioned queue (order per store), DMQ after 3 retries, 10 min TTL |

You can provide this as a paragraph, a bullet list, or just describe the scenario and let
the harness ask follow-up questions.

## Best practices by phase

### Spec (Phase 1) — what to build

The spec is technology-agnostic. It defines the business problem, not the Solace implementation.

1. **One agent = one decision.** If an agent assesses risk *and* proposes a fix, split it.
   Smaller agents are easier to test, eval, and replace. We split ImpactAgent (assess) from
   ReplenishmentAgent (propose) — each has focused tests and clear success criteria.

2. **Specify approval thresholds explicitly.** "Human approves" is too vague. "Store manager
   approves ≤ €500, regional manager above that" is testable.

3. **Define severity / routing paths upfront.** Each path through the workflow needs its own
   integration test case and eval dataset row. Missing paths = untested logic.

4. **Define structured output per agent.** Specify the exact JSON contract each agent returns.
   Without it, agents return free text and downstream logic can't parse the output.

5. **Use concrete example payloads, not just schemas.** A JSON schema says `quantity: integer`.
   An example says `"quantity": 40`. Examples catch ambiguities schemas miss and become the
   basis for test cases and eval datasets.

6. **List all data sources and expected schemas.** Agents need tools, tools need data. If the
   data source isn't specified, the tool implementation will be guesswork.

7. **Include resilience requirements.** What happens when a consumer crashes? When a message is
   duplicated? When an agent times out? These are testable scenarios, not afterthoughts.

8. **Every success criterion must map to a test.** If you can't describe how to verify it,
   rewrite it until you can. The spec template enforces this with test type, method, and
   passing condition columns.

9. **Distinguish correctness from quality.** Deterministic tests verify correctness
   (*does approve → publish?*). Evals verify quality (*are the right SKUs identified?*).
   Both are needed — they test different things.

### Plan (Phase 2) — how to build it

The plan is Solace-specific. It maps spec requirements to Solace capabilities and decisions.

10. **Define the topic taxonomy convention.** A convention like
    `{domain}/{entity}/{verb}/{country}/{storeId}/{id}` drives topic names, queue subscriptions,
    and fan-out patterns. Changing it later means rewriting entrypoints, queues, and simulators.

11. **Design fan-out subscribers.** The primary workflow consumes the trigger event,
    but who else needs it? Analytics? Audit? Monitoring? Each subscriber = a queue with its
    own subscription. Missing a subscriber means re-publishing events later.

12. **Decide real vs stubbed data.** Can tools access the data source? The Agent Mesh STR
    sandbox blocks host filesystem access on desktop. Plan for stubbed data if developing
    locally — and design stubs that cover all test cases.

13. **Plan where structured output is configured.** The spec defines the contract; in Agent
    Mesh, `output_schema_override` goes on workflow nodes, not agent YAML. This is a common
    gotcha — document it in the plan.

14. **Plan HITL scope and limitations.** HITL is per-toolset, not per-agent. Entrypoint-triggered
    workflows skip HITL silently. Evals need a separate agent/workflow without HITL. Plan for
    these constraints upfront.

### Tasks + Build (Phase 3-5) — tracking

15. **Keep the traceability matrix updated.** During Phase 3 (Tasks), every criterion gets a
    task. During Phase 5 (Test), every task gets a passing test. The matrix tracks this
    end-to-end: criterion → task → test → status.

## The SDD flow

The skill drives 6 phases with **5 human gates** where the harness stops and asks for approval.

```
Phase 0: Setup
  → scaffold project from templates, install tools, configure MCP
  → verify: broker reachable, sam works, MCP servers respond

Phase 1: Specify
  → generate sdd/spec.md (Event Storming, events, agents, tools, criteria)
  🔒 GATE 1: "Does this spec match your use case?"

Phase 2: Plan
  → generate sdd/plan.md (architecture, decisions, gaps)
  🔒 GATE 2: "Does this plan look right?"

Phase 3: Tasks
  → generate sdd/tasks.md (phased, dependency-ordered, exit criteria)
  🔒 GATE 3: "Are the phases and priorities right?"

Phase 4: Build (per task phase)
  → event design (EP MCP), code, infrastructure
  🔒 GATE 4: "Approve these broker changes?" (before queue creation)
  → agents, workflow, toolsets, entrypoint (sam config apply)

Phase 5: Test + Eval
  → testing pyramid: toolset validate → agent test → HITL → E2E → sam eval
  🔒 GATE 5: "Eval shows X/Y pass. Accept?"
```

Each gate presents the work and asks for explicit approval before proceeding.
**The harness never defers, skips, or deprioritizes anything without asking you first.**
If it hits a blocker or gets stuck (2-3 failed attempts), it triggers an ad-hoc gate:
explains what was tried, why it failed, and presents 2-3 options. You pick the path.

## What the harness does vs. what you do

| | Harness | You |
|---|---------|-----|
| Create Solace Cloud account | — | Browser (one-time) |
| Create API token | — | Browser (one-time) |
| Configure Gemini API key | — | Desktop app UI (one-time) |
| Everything else | Driven by skill | Review at gates |

## What the skill ships

One `cp -r` gives you everything:

| In the skill | Purpose |
|-------------|---------|
| `SKILL.md` | SDD flow driver + reference router |
| `references/` (13 files) | Agent Mesh patterns, constitution, sam CLI |
| `references/sdd-workflow.md` | Full workflow with 5 human gates |
| `templates/spec.md.template` | Spec structure (Event Storming, events, agents) |
| `templates/plan.md.template` | Plan structure (architecture, decisions, gaps) |
| `templates/tasks.md.template` | Tasks structure (phases, dependencies, exit criteria) |
| `templates/CLAUDE.md.template` | Harness context (fill in your scenario) |
| `templates/env.example` | Credentials template |
| `templates/broker-mcp-config.yaml` | Broker MCP config |
| `templates/docker-compose.yml` | Local broker fallback |
| `templates/ep-mcp.sh` | EP MCP wrapper |

## File convention

SDD-generated docs go in `sdd/` (lowercase filenames):
```
sdd/
├── spec.md       ← what to build
├── plan.md       ← how to build it
└── tasks.md      ← ordered work items
```

Everything else (project docs, build evidence, feedback) goes in `docs/` or root.
