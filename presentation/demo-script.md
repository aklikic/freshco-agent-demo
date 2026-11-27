# Demo Script

> Maps to `deck.md`. Each demo mode reinforces the deck's narrative:
> speed, control, resilience, day 2, democratization.

## Demo modes

| Mode | Duration | Audience | Deck slides covered |
|------|----------|----------|-------------------|
| **Conference** | 6 min | Mixed technical/business | Slide 7 (embedded in talk) |
| **DevEx** | 20 min | Technical audience | Slides 4-8 (expanded, build live) |
| **Business** | 10 min | Buyers/execs | Slides 3, 6-8 (focus on outcomes) |

---

## A. Conference demo (6 min) — embedded in Slide 7

### Setup before talk
- Broker MCP server running
- Agent Mesh desktop app running (agents + workflow deployed)
- Entrypoint connected
- Terminal + desktop app windows pre-arranged
- Font size large

### Beats

| # | Beat | Action | Deck theme | Fallback |
|---|------|--------|-----------|----------|
| 1 | The event | `python3 simulator/truck_delay.py` → show topic in broker console, fan-out to 3 queues | Speed | step-3-infra |
| 2 | Agents work | Show Activities → ImpactAgent finds at-risk SKUs → severity=high → ReplenishmentAgent proposes store 017 | Speed + Control | step-4-agents |
| 3 | Human approves | Trigger via desktop chat → approval card → approve → TransferRequested published | Resilience (governed) | step-4-agents |
| 4 | Eval gate | `sam eval run stockout-regression` → 5/5 pass. Break prompt → fails. Fix → passes. | Control | step-5-evals |

> Total: ~6 min. If a beat fails, `git checkout step-N` and narrate what would happen.

---

## B. DevEx demo (20 min) — "From spec to governed agents, harness-driven"

Best for technical audiences who want to see the build process.

### Maps to deck slides 4-8

| # | Beat | Action | Deck slide | Duration |
|---|------|--------|-----------|----------|
| 1 | Spec first | Show `sdd/spec.md` Event Storming diagram. "The harness generated this from a one-paragraph description." | Slide 4: Speed | 2 min |
| 2 | Infra by prompt | "Create a partitioned queue keyed by storeId with DMQ and TTL" → Broker MCP creates it → approve at gate | Slide 4: Speed | 3 min |
| 3 | Agents as code | Show agent YAML, workflow DAG. `sam config apply` → deployed. Show Activities trace. | Slide 4: Speed | 3 min |
| 4 | Eval gate | `sam eval run` → 5/5 pass. Break a prompt → eval fails. Fix → passes. "This is your CI gate." | Slide 5: Control | 3 min |
| 5 | HITL approval | Trigger via desktop chat → approval card → approve + deny paths. Show role-based routing. | Slide 6: Resilience | 3 min |
| 6 | E2E event-driven | `python3 simulator/truck_delay.py` → entrypoint triggers workflow automatically → result in Activities | Slide 4: Speed | 2 min |
| 7 | Day 2 story | "Same `sam config apply` deploys to Solace Cloud. Multi-region HA. Zero re-architecture." (narrate, don't demo) | Slide 8: Day 2 | 2 min |
| 8 | The skill | "Copy one directory. Start Claude Code. Describe your use case. The skill drives everything." | Slide 9: Democratize | 2 min |

### Talking points to weave in
- **Harness does ~90%** — event design (EP MCP), queues (Broker MCP), agent YAML (skill grounding), evals (sam eval)
- **Human gates at every transition** — spec review, plan review, infra approval, eval acceptance
- **Tools are stubbed** — STR sandbox can't access host filesystem. For production: SQL connector or K8s STR
- **HITL requires interactive session** — desktop chat or Slack/Teams, not background entrypoint
- **Honest about gaps** — 14 friction points documented. Credibility > hype.

---

## C. Business demo (10 min) — "30 seconds instead of 3 hours"

Best for buyers/execs who care about outcomes, not how it's built.

### Maps to deck slides 3, 6-8

| # | Beat | Show | Deck theme | Duration |
|---|------|------|-----------|----------|
| 1 | The problem | "Late trucks → empty shelves → lost sales. Today: someone notices hours later." | Slide 3: Problem | 1 min |
| 2 | The event | Truck simulator publishes. Show the topic. Show fan-out to 3 queues. | Speed | 1 min |
| 3 | Agents respond | Activities: ImpactAgent → severity=high → ReplenishmentAgent → store 017, €44 | Speed | 2 min |
| 4 | Human decides | Approval card → approve. "Store manager blocked above €500 — regional manager approves." | Resilience | 1 min |
| 5 | Action + resilience | WMS consumes. Kill consumer → restart → redelivered, none lost. | Resilience | 2 min |
| 6 | Quality gate | `sam eval run` → 5/5 pass. "Every agent decision verified against the spec." | Control | 1 min |
| 7 | Day 2 | "Same config → Solace Cloud. Multi-region. Zero ops." | Day 2 | 1 min |
| 8 | Close | "Shelves stay full. Manager approved in 30 seconds. Every decision audited, costed, tested." | All | 1 min |

---

## Deliverables to leave behind

| Deliverable | Location |
|------------|----------|
| Reference implementation | This repo — clone and run |
| Reusable skill | `.claude/skills/agent-mesh/` — copy to any project |
| DX feedback | `docs/solace-dx-feedback.md` — 14 friction points |
| SDD methodology | `docs/sdd-methodology.md` — the process + domain extension path |
| Build evidence | `setup-log.md` — every command, error, fix |
| Presentation | `presentation/deck.md` + this script |

## Rehearsal checklist

- [ ] Broker MCP server running (`CONFIG_FILE=./broker-mcp-config.yaml ~/go/bin/server`)
- [ ] Agent Mesh desktop app running (agents + workflow deployed)
- [ ] Entrypoint connected (check Activities for binding)
- [ ] All tokens valid
- [ ] `python3 simulator/truck_delay.py` publishes successfully
- [ ] `sam eval run stockout-regression` passes (5/5)
- [ ] Desktop app: uncheck "Show my sessions only" for entrypoint tasks
- [ ] Fallback branches tested: `git checkout step-N-*`
- [ ] Backup recording on laptop
- [ ] Font size large; windows pre-arranged
