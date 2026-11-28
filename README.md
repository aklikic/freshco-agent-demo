# FreshCo Stock-out Firefighter

> https://github.com/aklikic/freshco-agent-demo

**Reference implementation** of event-driven, governed AI agents on the Solace platform,
built with Claude Code using harness-driven spec-driven development.

A delivery truck to store 042 is 3 hours late. Agents detect which products will run out,
propose a store-to-store transfer, route it through human approval, and execute — all
triggered by an event, in under 60 seconds.

### Key outcomes

- **Speed** — from business problem to working governed agents in hours, harness drives ~90%
- **Control** — 38 success criteria, eval gate (5/5 pass), regression blocking
- **Resilience** — HITL, partitioned queues, DMQ, retry chains, audit — governed from day 1
- **Production-ready** — same config locally and on Solace Cloud, multi-region HA, zero re-architecture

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

| File | Purpose |
|------|---------|
| [presentation/deck.md](presentation/deck.md) | 11-slide deck — speed, control, resilience, day 2, democratize |
| [presentation/demo-script.md](presentation/demo-script.md) | Demo beats aligned with deck slides |

### Give feedback to Solace

| File | Purpose |
|------|---------|
| [docs/solace-dx-feedback.md](docs/solace-dx-feedback.md) | 14 friction points with workarounds and suggestions |

---

## Current scope and next steps

**Built for Claude Code** — the skill, templates, and RUN-DEMO.md instructions are designed
for Claude Code as the harness. The domain knowledge (references, constitution) is
harness-agnostic, but the SDD workflow and project detection logic are Claude Code-specific.

**Next steps:**
- **Multi-harness support** — adapt the skill for Cursor, Copilot, Windsurf, and other
  AI coding assistants. The domain knowledge transfers; the skill format and triggers need
  adaptation per harness.
- **Domain extension** — restructure as modular building blocks that plug into any SDD
  framework (SpecKit, OpenSpec, custom). See [docs/sdd-methodology.md](docs/sdd-methodology.md).
- **Separate skill repo** — publish as a standalone plugin installable via harness
  plugin marketplaces.

---

**Prototype disclaimer:** This is a proof-of-concept demo, not production software.
The agents, tools, workflows, and skill have not been hardened or security-tested.
Use as a reference and starting point — additional testing, error handling, and
security review are required before any production use.

All company names in the scenario are fictional.
