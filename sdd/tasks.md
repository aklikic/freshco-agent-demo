# Tasks

> Dependency-ordered tasks derived from [plan.md](plan.md), implementing [spec.md](spec.md).
> Each phase ends with a git branch checkpoint (optional — useful for demos and rollbacks).
> Tasks within a phase are sequential unless marked parallel.

### What changed during build

- **All phases 0-6 completed.** Phase 7 (rehearsal) partially done.
- **T43:** ReplenishmentAgent built as native Agent Mesh agent (not LangGraph).
- **T44 (LangGraph/A2A swap):** deferred — not on critical path.
- **T46b added:** event mesh entrypoint (not in original task list).
- **T41 tools:** stubbed with hardcoded data (STR sandbox constraint).
- **T53 (CI gate), T54 (Experiment Lab), T55 (token budgets):** deferred.
- **Eval approach:** separate eval agent + eval workflow to work around HITL stickiness bug.

See `setup-log.md` for the full build evidence.

## Task dependency graph

```mermaid
flowchart TD
    subgraph P0["Phase 0 — Setup"]
        T01[T01: Solace Cloud account + broker]
        T02[T02: Install Agent Mesh]
        T03[T03: MCP servers]
        T04[T04: LLM providers]
        T05[T05: Project scaffolding]
        T01 --> T03
        T02 --> T03
    end

    subgraph P1["Phase 1 — Event design"]
        T11[T11: EP domain + events + schemas]
        T12[T12: EP applications + ownership]
        T13[T13: Export AsyncAPI]
        T11 --> T12
        T12 --> T13
    end

    subgraph P2["Phase 2 — Code from spec"]
        T21[T21: SQLite seed data]
        T22[T22: Truck simulator]
        T23[T23: WMS consumer]
        T21 --> T22
        T21 --> T23
    end

    subgraph P3["Phase 3 — Infrastructure"]
        T31[T31: Fan-out queues]
        T32[T32: Partitioned WMS queue]
        T33[T33: Infra-as-code]
        T31 --> T33
        T32 --> T33
    end

    subgraph P4["Phase 4 — Agents"]
        T41[T41: ImpactAgent]
        T42[T42: Decision node]
        T43[T43: ReplenishmentAgent native]
        T44[T44: LangGraph + A2A swap]
        T45[T45: ApprovalAgent + HITL]
        T46[T46: Workflow DAG]
        T47[T47: End-to-end integration]
        T41 --> T42
        T42 --> T46
        T43 --> T46
        T45 --> T46
        T46 --> T47
    end

    subgraph P5["Phase 5 — Governance + evals"]
        T51[T51: Eval dataset]
        T52[T52: Evaluators]
        T53[T53: CI gate]
        T54[T54: Experiment Lab]
        T55[T55: Token budgets]
        T51 --> T52
        T52 --> T53
        T52 --> T54
    end

    subgraph P6["Phase 6 — Skill + SDD proposal"]
        T61[T61: Agent Mesh skill for Claude Code]
        T62[T62: Solace SDD proposal]
    end

    subgraph P7["Phase 7 — Rehearsal"]
        T71[T71: Dry runs + timing]
        T72[T72: Backup recordings]
        T73[T73: One-slide summary]
        T74[T74: Fallback branch test]
    end

    P0 --> P1
    P1 --> P2
    P2 --> P3
    P3 --> P4
    P4 --> P5
    P5 --> P6
    P6 --> P7

    style T01 fill:#3498db,color:#fff
    style T11 fill:#9b59b6,color:#fff
    style T21 fill:#e67e22,color:#fff
    style T31 fill:#e67e22,color:#fff
    style T41 fill:#e74c3c,color:#fff
    style T46 fill:#e74c3c,color:#fff
    style T51 fill:#1abc9c,color:#fff
    style T61 fill:#f39c12,color:#fff
    style T71 fill:#27ae60,color:#fff
```

---

## Phase 0 — Setup (branch: `step-0-setup`)

### T01: Solace Cloud account + broker
- **Do:** Create Solace Cloud free-tier account. Create a broker service (closest EU region).
  Save connection details (host, port, username, password, VPN name) in `.env`.
  Also add a `docker-compose.yml` with `solace/solace-pubsub-standard` so the demo can
  run against a local broker if preferred.
- **Where:** Solace Cloud console (manual) + Claude Code (Docker config).
- **Exit:** MQTT test publish/subscribe round-trips successfully.

### T02: Install Agent Mesh
- **Do:** Install Solace Agent Mesh. Check current docs for install path (`pip install solace-agent-mesh`
  or desktop app). Verify Community vs Enterprise trial availability.
- **Where:** CLI.
- **Exit:** `sam --version` returns a valid version. `sam` can list default agents.

### T03: MCP servers (depends on T01, T02)
- **Do:** Install + configure Event Portal MCP server and Broker MCP server in Claude Code settings.
  Test each with a read-only prompt.
- **Where:** Claude Code (edit `.claude/settings`).
- **Exit:** "List application domains" returns a response from EP MCP. "List queues" returns a
  response from Broker MCP.

### T04: LLM providers (parallel with T01)
- **Do:** Configure Gemini (already available locally). Use two tiers for the eval comparison:
  one frontier (e.g. Gemini 2.5 Pro) and one cheaper (e.g. Gemini 2.5 Flash).
  Configure API keys in `.env`.
- **Where:** Claude Code.
- **Exit:** Both models respond to a test prompt via Agent Mesh.

### T05: Project scaffolding (parallel with T03, T04)
- **Do:** Write `.env.example` (documenting every variable), `.gitignore` (secrets, DB, caches),
  update `README.md` with setup instructions.
- **Where:** Claude Code.
- **Exit:** `git clone` + follow README → environment ready.

**Phase 0 exit criteria:**
- Broker reachable, Agent Mesh running, both MCP servers responding, two LLM providers working
- `git tag step-0-setup && git branch step-0-setup`

---

## Phase 1 — Event design (branch: `step-1-spec`)

### T11: Event Portal domain + events + schemas (depends on P0)
- **Do:** Via Event Portal MCP: create application domain "FreshCo Store Ops". Create 7 events
  matching spec.md section 6:
  - Boundary events (5, with topics): ShipmentDelayed, TransferApproved, TransferDenied,
    TransferRequested, TransferCompleted
  - Workflow-internal events (2, no topics): ImpactAssessed, TransferProposed
  Set JSON schemas and topic patterns per the taxonomy.
- **Where:** Claude Code (EP MCP) → verify in EP console.
- **Exit:** 7 events visible in EP with valid schemas. 5 boundary events have topic patterns
  matching the taxonomy. 2 internal events are marked as workflow-internal.

### T12: Applications + ownership (depends on T11)
- **Do:** Via EP MCP: create 5 applications (TruckSimulator, StoreOpsAgents, WMS, Analytics, Audit).
  Set pub/sub ownership: TruckSimulator publishes ShipmentDelayed; StoreOpsAgents publishes
  TransferApproved, TransferDenied, and TransferRequested; WMS publishes TransferCompleted;
  all consume as per spec.
- **Where:** Claude Code (EP MCP) → verify in EP console.
- **Exit:** EP shows correct pub/sub relationships between apps and events.

### T13: Export AsyncAPI (depends on T12)
- **Do:** Export AsyncAPI specs for each application into `specs/`. Validate with `asyncapi validate`.
- **Where:** Claude Code (EP MCP or EP console download).
- **Exit:** `specs/` contains valid AsyncAPI files. (EP MCP confirmed to support AsyncAPI export.)

**Phase 1 exit criteria:**
- EP catalog complete, AsyncAPI files exported and valid
- `git tag step-1-spec && git branch step-1-spec`

---

## Phase 2 — Code from spec (branch: `step-2-codegen`)

### T21: SQLite seed data (depends on P1)
- **Do:** Create `data/seed.sql` and `data/seed.py`. Seed 3 stores (042, 017, 089) with location
  data and transfer times. ~30 SKUs across categories (perishable, non-perishable, frozen).
  Hourly sales curves for 08:00–20:00. Stock levels set so store 042 has clear at-risk SKUs
  for the demo scenario.
- **Where:** Claude Code.
- **Exit:** `SELECT * FROM inventory WHERE store_id = '042'` returns ~30 rows with sensible values.
  Manual calculation confirms milk/bread will stock out in the demo scenario (3-hour delay).

### T22: Truck simulator (depends on T21)
- **Do:** Create `simulator/truck_delay.py`. Publishes ShipmentDelayed over MQTT to topic
  `logistics/shipment/delayed/NL/{storeId}/{shipmentId}`. Configurable via CLI args or `.env`
  (store ID, delay minutes, SKUs on board). Payload matches spec.md section 6.1.
- **Where:** Claude Code.
- **Exit:** Run simulator → message visible in broker Try-Me or `mosquitto_sub`. Payload validates
  against ShipmentDelayed schema.

### T23: WMS consumer (parallel with T22, depends on T21)
- **Do:** Create `wms/consumer.py`. Subscribes to `q.wms.transfers`. Deduplicates on transferId
  (in-memory set or SQLite). Logs transfer details clearly. Publishes TransferCompleted.
- **Where:** Claude Code.
- **Exit:** Send a test TransferRequested → consumer logs it. Send the same message again → no
  duplicate processing. TransferCompleted published.

**Phase 2 exit criteria:**
- Simulator publishes, WMS consumes and deduplicates, seed data supports the demo scenario
- `git tag step-2-codegen && git branch step-2-codegen`

---

## Phase 3 — Infrastructure (branch: `step-3-infra`)

### T31: Fan-out queues (depends on P2)
- **Do:** Via Broker MCP (requires `enable_write_tools: true` in broker-config.yaml).
  Propose → wait for approval → apply: create 3 queues with topic subscriptions on
  `logistics/shipment/delayed/>`:
  - `q.storeops.delays` (non-exclusive, for agent workflow)
  - `q.analytics.delays` (non-exclusive, for analytics consumer)
  - `q.audit.all` (non-exclusive, subscription on `>` for all broker events)
  Note: agent-level audit (decisions, tool calls, token usage) comes from Agent Mesh's built-in
  observability, not this queue. This queue captures the event trail.
- **Where:** Claude Code (Broker MCP) → verify in Broker console.
- **Exit:** Simulator publish → message appears in all 3 queues (fan-out proven).

### T32: Partitioned WMS queue (parallel with T31)
- **Do:** Via Broker MCP: create `q.wms.transfers` with:
  - Partitioned, key = storeId (from topic level 5)
  - DMQ: `q.wms.transfers.dmq`
  - TTL: 10 minutes
  - Max redelivery: 3
  - Topic subscription: `store/transfer/requested/>`
- **Where:** Claude Code (Broker MCP) → verify in Broker console.
- **Exit:** Queue exists with correct settings. Note in gap tracker if partition key config needs
  Broker console instead of MCP.

### T33: Infra-as-code (depends on T31, T32)
- **Do:** Capture all queue/subscription config in `infra/` as a reproducible script
  (Terraform with Solace provider, or SEMP API calls). Include a teardown script.
- **Where:** Claude Code.
- **Exit:** Delete all queues → run script → all queues recreated with correct settings.

**Phase 3 exit criteria:**
- 4 queues configured, fan-out proven, infra reproducible from code
- `git tag step-3-infra && git branch step-3-infra`

---

## Phase 4 — Agents (branch: `step-4-agents`)

### T41: ImpactAgent (depends on P3)
- **Do:** Create Agent Mesh agent config (YAML) for ImpactAgent. Implement SQL tool that queries
  SQLite: inventory + hourly sales → projected stock at revised ETA → at-risk SKUs. Output matches
  spec.md section 7.1.
  Note: the SQL tool does the real calculation — the LLM formats the output. The demo result
  is deterministic given the seed data.
- **Where:** Claude Code.
- **Exit:** Feed ShipmentDelayed payload for store 042 → returns at-risk SKUs. Verify milk and bread
  are flagged, beer and soap are safe (matches manual calculation against seed data).

### T42: Decision node (depends on T41)
- **Do:** Configure decision node (`type: decision`) in workflow. Classification rules per spec.md
  section 7.2: low (no risk), medium (non-perishable ≤ 5), high (perishable or > 5 SKUs).
  Routes: low → log only; medium → ReplenishmentAgent → auto-approve → publish;
  high → ReplenishmentAgent → ApprovalAgent (HITL) → publish.
- **Where:** Claude Code.
- **Exit:** Test all 3 severity levels with crafted inputs. Medium skips ApprovalAgent. High
  triggers HITL.

### T43: ReplenishmentAgent — native first (parallel with T41, T42)
- **Do:** Create ReplenishmentAgent as a native Agent Mesh agent with the inventory-tools
  toolset (lookup_store_directory, query_store_inventory). Given at-risk SKUs + store directory,
  finds the nearest store with surplus and proposes a transfer. Output matches spec.md section 7.3.
- **Where:** Claude Code.
- **Exit:** Agent running in Agent Mesh. Given demo at-risk SKUs → proposes transfer from store 017
  with correct quantities and cost.

### T44: ReplenishmentAgent — LangGraph + A2A swap (deferred)
- **Do:** Re-implement ReplenishmentAgent in LangGraph (Python), expose via A2A, connect through
  A2A proxy. The native agent from T43 is replaced — same behavior, different framework.
  This demonstrates cross-framework interop (demo point #3).
- **Where:** Claude Code (LangGraph agent) + AM desktop (A2A proxy config — not a declarative kind).
- **Exit:** Workflow calls ReplenishmentAgent via A2A proxy instead of native agent. Same output.
- **Note:** A2A proxy is not a declarative config kind — must be managed via UI or REST API.
  Logged as DX observation.

### T45: ApprovalAgent + HITL (parallel with T43)
- **Do:** Create ApprovalAgent with three tools:
  1. `approval_router` — checks transfer cost against user role. If store mgr and cost > €500,
     returns "escalate to regional manager". Otherwise proceeds.
  2. `submit_transfer` — with `hil.require_approval: true`. Shows approval card in AM desktop.
  3. `publish_decision` — on approval, publishes TransferApproved to
     `store/transfer/approved/...`; on denial, publishes TransferDenied to
     `store/transfer/denied/...`. Both hit the audit queue via `>` subscription.
- **Where:** Claude Code.
- **Exit:** High-severity transfer → approval card appears. Store manager blocked above €500.
  Regional manager can approve any amount. TransferApproved/TransferDenied events appear in
  audit queue.

### T46: Workflow DAG (depends on T42, T44, T45)
- **Do:** Create workflow YAML that wires the full flow:
  1. Event trigger from `q.storeops.delays`
  2. `type: agent` → ImpactAgent
  3. `type: decision` → severity (low / medium / high)
  4. Low → log only, end
  5. Medium → `type: agent` → ReplenishmentAgent (A2A) → `type: tool` → publish (auto-approved)
  6. High → `type: agent` → ReplenishmentAgent (A2A) → `type: agent` → ApprovalAgent (HITL) → `type: tool` → publish
  Workflow matches the DAG in plan.md.
- **Where:** Claude Code → verify flow in AM desktop workflow visualizer.
- **Exit:** Workflow loads without errors. Visual in AM desktop matches expected DAG.

### T46b: Event mesh entrypoint (depends on T46)
- **Do:** Create an event mesh entrypoint that connects the Agent Mesh desktop app to the
  Solace Cloud broker and triggers the workflow on incoming ShipmentDelayed events.
  Config: `entrypoints/stockout-trigger.yaml` with:
  - `broker_url`: cloud broker SMF endpoint (tcps://...)
  - `existingQueueName: q.storeops.delays` (pre-provisioned queue from Phase 3)
  - `targetWorkflowName: stockout-firefighter`
  - `inputExpression: "input.payload:"` to pass the event payload as workflow input
  - `acknowledgmentPolicy: on_completion` with timeout
  Add `entrypoints` to manifest resources.
- **Where:** Claude Code (declarative config YAML) → `sam config apply`
- **Exit:** Truck simulator publishes ShipmentDelayed → event arrives in q.storeops.delays →
  entrypoint triggers workflow → workflow runs end-to-end automatically.

### T47: End-to-end integration (depends on T46b)
- **Do:** Run the full flow: simulator → workflow → approval → WMS. Verify every step logs to
  `q.audit.all`. Test all 3 severity paths.
- **Where:** CLI + AM desktop + Broker console.
- **Exit:** All functional criteria pass (F1–F10 from spec.md section 11). Governance (G1–G5) and
  evaluation (E1–E7) criteria are covered in Phase 5.

**Phase 4 exit criteria:**
- Full agent workflow runs end-to-end, HITL works, A2A proven, audit complete
- `git tag step-4-agents && git branch step-4-agents`

---

## Phase 5 — Governance + evals (branch: `step-5-evals`)

### T51: Eval dataset (depends on P4)
- **Do:** Create `evals/dataset.yaml` with ~10 test cases:
  1. Normal delay (3 hours, perishable at risk → high severity)
  2. Short delay (30 min, no SKU at risk → low severity)
  3. Medium delay (non-perishable only → medium severity)
  4. Large delay (many SKUs → high severity, > 5 items)
  5. All stores out of stock (no source store available)
  6. Cost exactly €500 (boundary: store mgr can approve)
  7. Cost €501 (boundary: store mgr blocked, regional approves)
  8. Duplicate event (idempotency test)
  9. Invalid payload (missing fields)
  10. Multi-store scenario (two stores delayed simultaneously)
- **Where:** Claude Code.
- **Exit:** Dataset covers all severity levels, boundary conditions, and error cases.

### T52: Evaluators (depends on T51)
- **Do:** Create evaluator configs:
  - **Tool match:** ImpactAgent calls SQL tool with correct query
  - **Response match:** at-risk SKUs match expected list for each test case
  - **LLM judge:** factuality check — does the agent's reasoning match the data?
- **Where:** Claude Code.
- **Exit:** `sam eval` runs all evaluators against the dataset without config errors.

### T53: CI gate (depends on T52)
- **Do:** Create `.github/workflows/eval.yml`. Runs `sam eval` on PR. Blocks merge on failure.
- **Where:** Claude Code.
- **Exit:** Intentionally break a prompt → push → CI fails. Fix it → CI passes.

### T54: Experiment Lab (depends on T52)
- **Do:** Run the eval dataset against both LLM providers in Experiment Lab. Capture screenshots
  showing side-by-side model comparison with scores.
- **Where:** AM desktop (Experiment Lab UI).
- **Exit:** Screenshot saved to `docs/screenshots/`. Scores show meaningful difference between models.

### T55: Token budgets (parallel with T51–T54)
- **Do:** Configure token budgets per agent in Agent Mesh config. Set a low budget for one agent
  to demonstrate the warning/block behavior.
- **Where:** Claude Code (YAML config) → verify in AM dashboard.
- **Exit:** Agent hitting budget limit produces visible warning. Note in gap tracker if budget
  config is Enterprise-only or UI-only.

**Phase 5 exit criteria:**
- Evals pass, CI gate works, Experiment Lab comparison captured, token budgets configured
- `git tag step-5-evals && git branch step-5-evals`

---

## Phase 6 — Skill + SDD proposal (branch: `step-6-agent-mesh-skill`)

### T61: Agent Mesh skill for Claude Code (depends on P5)
- **Do:** Write Agent Mesh skills matching the existing `solace-messaging-skills` pattern
  (SKILL.md router + `references/` folder + lazy loading + WebFetch on demand). These serve
  as both a working tool and a prototype of what `solace-agent-mesh-skills` could become.

  **Follow the existing skill architecture from SolaceProducts/agent-plugins:**
  ```
  plugins/solace-agent-mesh-skills/
  ├── .claude-plugin/              # plugin definition (name, description, triggers)
  ├── evals/                       # trigger + output eval corpora
  │   ├── trigger-eval.jsonl       # "does the skill fire on the right prompts?"
  │   └── output-eval.jsonl        # "does the output honor the skill contract?"
  └── skills/
      ├── solace-agent-development/
      │   ├── SKILL.md              # meta-controller: routes to references by intent
      │   └── references/
      │       ├── agents.md         # agent YAML config, tool definitions, system prompts
      │       ├── a2a-proxy.md      # A2A proxy setup, agent card, external agent integration
      │       └── components.md     # component lifecycle, config schema
      ├── solace-workflow-patterns/
      │   ├── SKILL.md
      │   └── references/
      │       ├── workflows.md      # DAG design, node types (agent, decision, tool, switch, map, loop)
      │       ├── hitl.md           # HITL config, type:agent pattern, approval_message, timeout
      │       ├── event-triggers.md # subscribing workflows to queues/topics
      │       └── decision-nodes.md # decision node config (Oct 2026 feature)
      ├── solace-agent-mesh-governance/
      │   ├── SKILL.md
      │   └── references/
      │       ├── evals.md          # eval datasets, evaluator config, sam eval usage
      │       ├── experiment-lab.md # model comparison, scoring
      │       ├── token-budgets.md  # per-agent budget config, warnings
      │       └── rbac.md           # role-to-scope, user-to-role, enterprise config
      └── solace-agent-mesh-cli/
          ├── SKILL.md
          └── references/
              ├── sam-commands.md    # all sam subcommands, flags, expected output formats
              ├── sam-config.md      # sam config plan/apply, list agents/workflows
              ├── sam-eval.md        # sam eval invocation, --output json, parsing results
              └── sam-task.md        # sam task send, --hil-approve/--hil-deny, response format
  ```

  **Each SKILL.md must follow these patterns (from the existing messaging skill):**
  1. YAML frontmatter: name, trigger conditions, allowed tools (include `Bash` for CLI skills)
  2. Meta-controller routing: map user intent → specific reference file
  3. Lazy loading: "Read ONLY what you need, when you need it"
  4. WebFetch on demand: pull live docs from docs.solace.com when references are stale
  5. Invariants: content traceable to canonical Solace docs, no hardcoded versions,
     verification checklist generated per session
  6. Delegation: "for topic design → `solace-topic-best-practices` skill;
     for queue config → Broker MCP; for event schemas → EP MCP"
  7. CLI interaction patterns: reference docs include exact `sam` commands, flags, and
     expected output formats so the skill can guide Claude Code to run and parse them
     via Bash — no MCP wrapper needed

  Verified against current Solace docs (not just what we learned — patterns may have changed).
- **Where:** Claude Code.
- **Exit:**
  - Fresh "build an agent workflow with HITL" prompt in a clean session produces correct
    Agent Mesh config (SKILL.md routing works)
  - Trigger evals pass: skill fires on agent/workflow prompts, stays silent on messaging prompts
  - Output evals pass: generated config follows Solace conventions
  - Skills delegate to messaging skills and MCP servers where appropriate
  - Content cross-checked against live Solace docs via WebFetch

### T62: Solace SDD proposal (parallel with T61)
- **Do:** Write `docs/solace-dx-feedback.md` — a concrete proposal for how Solace could add
  native spec-driven development to Agent Mesh. Based on gaps we hit building this demo.
  Structure:

  **Part 1 — The DX coverage gap**
  1. Current state: messaging layer has skills + MCP; agentic layer has neither
  2. Evidence table: what we could do via harness vs. what required CLI/console/manual work
  3. Impact: developers building Agent Mesh agents in Claude Code have zero grounding today

  **Part 2 — Proposed skill architecture (layered extension)**
  1. Design principle: separate skill plugin, same repo (`SolaceProducts/agent-plugins`),
     follows the identical pattern as `solace-messaging-skills` (SKILL.md router +
     `references/` folder + lazy loading + WebFetch + trigger/output evals)
  2. Proposed package structure: 4 skills × SKILL.md + references/ (see T61 for full tree)
  3. Why layered not monolithic: different audience (AI engineer vs messaging dev),
     different change velocity (3 runtime gens vs stable JCSMP), different output
     (YAML config vs application code)
  4. Delegation model: agentic skills reference `solace-topic-best-practices` for topic
     design and `Broker MCP` for queue config — no duplication
  5. Proof: T61 is a working prototype that demonstrates the pattern fits

  **Part 3 — Proposed SDD loop**
  1. What we did manually: spec → plan → tasks → implement → eval gate (Claude Code as harness)
  2. What exists today: `sam eval` (strong), `sam config plan/apply` (good), declarative YAML
  3. Proposed additions: `spec.yaml` format, `sam validate`, `sam scaffold`, conformance dashboard
  4. User journey: spec → scaffold → validate → eval → deploy → drift-detect
  5. Mermaid diagram of the proposed SDD lifecycle

  **Part 4 — Agent Mesh MCP server proposal**
  1. Gap: Broker MCP (60 tools) + EP MCP exist, but no Agent Mesh MCP
  2. Proposed tools: list/create agents, list/create workflows, trigger workflow,
     run eval, get eval results, list agent interactions, get token usage
  3. Impact: completes the harness-native experience — no need to shell out to `sam`

  **Part 5 — Competitive positioning + roadmap**
  1. Competitor gap analysis: LangGraph/CrewAI/Bedrock have no governance loop at all
  2. Quick wins (one quarter): agentic skills package, `sam validate`
  3. Medium term: Agent Mesh MCP server, `sam scaffold` from spec
  4. Long term: conformance dashboard, production drift detection

  Include Mermaid diagrams for: skill architecture layers, SDD lifecycle, MCP coverage map.
- **Where:** Claude Code.
- **Exit:** Proposal is concrete enough to present to Solace product team. Grounded in real gaps
  from this project, not generic feature requests. Includes the layered skill architecture with
  clear rationale for why it's an extension (not a rewrite) of the existing plugin ecosystem.

**Phase 6 exit criteria:**
- Skill loads and grounds correctly
- SDD proposal is complete, with diagrams and competitive positioning
- `git tag step-6-agent-mesh-skill && git branch step-6-agent-mesh-skill`

---

## Phase 7 — Rehearsal

### T71: Demo scripts + dry runs (depends on P6)
- **Do:**
  1. Create `scripts/reset.sh` — purge queues + reseed DB for a clean demo run
  2. Create `scripts/preflight.sh` — verify broker reachable, Agent Mesh running,
     LLM responding, queues exist, DB seeded. Prints go/no-go before demo.
  3. Run both demo scripts (DevEx and Business) end-to-end 3 times each. Time them.
- **Where:** Full stack.
- **Exit:** DevEx demo ≤ 20 min, Business demo ≤ 10 min (consistently across 3 runs).
  Preflight passes before each run.

### T72: Backup recordings (depends on T71)
- **Do:** Screen-record both demos. Save to local (not committed).
- **Where:** Screen recorder.
- **Exit:** Videos playable offline, clearly show the full flow.

### T73: One-slide summary (parallel with T71)
- **Do:** Create a single slide: business problem → architecture diagram → value delivered.
- **Where:** Any slide tool.
- **Exit:** Slide is readable at presentation distance, tells the story in one visual.

### T74: Fallback branch test (depends on T71)
- **Do:** Test every fallback branch: `git checkout step-N-*` → demo resumes cleanly from that point.
- **Where:** Terminal.
- **Exit:** All branches work. Recovery time from any branch < 30 seconds.

**Phase 7 exit criteria:**
- Both demos rehearsed, timed, recorded; fallbacks tested
- `git tag main` (final)

---

## Summary

| Phase | Tasks | Key risk |
|-------|-------|----------|
| 0 Setup | 5 | Agent Mesh install path may have changed |
| 1 Event design | 3 | EP MCP is EA — API may change; AsyncAPI export confirmed |
| 2 Code from spec | 3 | Low risk — straightforward Python + SQL |
| 3 Infrastructure | 3 | Partition key config via MCP unverified |
| 4 Agents | 7 | Highest complexity: A2A proxy, HITL, workflow wiring |
| 5 Governance | 5 | Enterprise-only features may be blocked on free tier |
| 6 Skill + SDD proposal | 2 | Docs may be stale (verify against latest) |
| 7 Rehearsal | 4 | Timing — demos must fit in the time budget |
| **Total** | **32** | |