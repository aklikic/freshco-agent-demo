# FreshCo Stock-out Firefighter

> https://github.com/aklikic/freshco-agent-demo

**Reference implementation** of event-driven, governed AI agents on the Solace platform,
built with Claude Code using harness-driven spec-driven development.

A delivery truck to store 042 is 3 hours late. Agents detect which products will run out,
propose a store-to-store transfer, route it through human approval, and execute — all
triggered by an event, in under 60 seconds.

### Key outcomes

- **Rapid delivery** — AI-native, harness drives the lifecycle
- **Controlled outcomes** — human gates, success criteria validated at every stage
- **Production-ready** — zero re-architecture, scale by design
- **Governance built in** — HITL, audit trail, RBAC, token budgets, eval gates from day 1

---

## "I want to..."

### Explore the use case

See [USE-CASE.md](USE-CASE.md) — architecture, SDD docs, implementation details.

### Run the demo

Tell Claude Code: `"Help me set up and run the FreshCo demo following RUN-DEMO.md"`

### Build my own use case

```bash
cp -r .claude/skills/agent-mesh /path/to/your-project/.claude/skills/
```

| File | Purpose |
|------|---------|
| [.claude/skills/agent-mesh/](.claude/skills/agent-mesh/) | Standalone skill — 21 files, copy and go |
| [docs/solace-sdd-getting-started.md](docs/solace-sdd-getting-started.md) | How to get started |

### Understand the SDD process

| File | Purpose |
|------|---------|
| [docs/sdd-methodology.md](docs/sdd-methodology.md) | Why SDD, the process, standalone vs domain extension |
| [docs/ci-cd.md](docs/ci-cd.md) | CI/CD pipeline — stages, environment promotion, rollback, GitHub Actions example |

### Present at a conference

**Title:** AI-Driven Development for Event-Driven AI Agents

**Abstract:** What if you could go from a business problem to a production-ready,
governed AI agent system — in a single session? This talk shows how spec-driven
development with an AI harness transforms the way we build event-driven agent solutions.
Using a real use case (grocery supply chain stock-out response), we demonstrate: an AI
harness that drives the full lifecycle from spec to eval, human gates at every critical
transition, deterministic tests and offline/online evals for controlled outcomes, and
Solace's platform providing event infrastructure, agent orchestration, and governance
across all layers. Live demo included.

| File | Purpose |
|------|---------|
| [presentation/deck.html](presentation/deck.html) | HTML deck — Mermaid charts, speaker notes (S key), clickable SDD steps |
| [RUN-DEMO.md](RUN-DEMO.md) | Demo scenarios — harness-guided with 3 scenarios |

### Give feedback to Solace

| File | Purpose |
|------|---------|
| [docs/solace-dx-feedback.md](docs/solace-dx-feedback.md) | 14 friction points with workarounds and suggestions |

---

## Current scope and next steps

**Built with Claude Code** using Claude Opus as the harness model. The skill, templates,
and RUN-DEMO.md instructions are designed for Claude Code. The domain knowledge (references,
constitution) is harness-agnostic, but the SDD workflow and project detection logic are
Claude Code-specific. No model optimisation has been done — the skill works but could
benefit from testing with different model tiers (e.g. Sonnet for routine tasks, Opus for
spec generation and complex reasoning).

**Next steps:**
- **Multi-harness support** — adapt the skill for Cursor, Copilot, Windsurf, and other
  AI coding assistants. The domain knowledge transfers; the skill format and triggers need
  adaptation per harness.
- **Domain extension** — restructure as modular building blocks that plug into any SDD
  framework (SpecKit, OpenSpec, custom). See [docs/sdd-methodology.md](docs/sdd-methodology.md).
- **Separate skill repo** — publish as a standalone plugin installable via harness
  plugin marketplaces.
- **Harness model optimisation** — test which model tiers work best for each SDD phase
  (e.g. smaller models for code generation, larger for spec reasoning and eval design).

---

**Prototype disclaimer:** This is a proof-of-concept demo, not production software.
The agents, tools, workflows, and skill have not been hardened or security-tested.
Use as a reference and starting point — additional testing, error handling, and
security review are required before any production use.

**Tested on macOS only.** The harness adapts commands for your platform automatically,
but Windows and Linux have not been verified.

All company names in the scenario are fictional.
