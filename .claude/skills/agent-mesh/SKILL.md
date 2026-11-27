---
name: solace-agent-mesh-development
description: Build, test, and deploy Solace Agent Mesh agents, workflows, toolsets, and entrypoints. Grounded in real build experience from the FreshCo Stock-out Firefighter demo.
triggers:
  - agent mesh
  - sam config
  - sam eval
  - sam task
  - sam toolset
  - workflow
  - toolset
  - entrypoint
  - HITL
  - human in the loop
  - approval
  - Agent Mesh
allowed_tools: Read Grep Glob Bash Write Edit WebFetch
---

# Solace Agent Mesh Development Skill

You have access to Solace Agent Mesh development guidance grounded in real build experience.

**Read ONLY the reference file you need, when you need it.** Do not read all files upfront.

## Routing — find the reference by your question

| Question | Read this reference | Built-in skill (desktop app) |
|----------|-------------------|------------------------------|
| How to structure a config repo? Manifest? | `references/project-structure.md` | `sam-concepts`, `sam-docs` |
| How to write an agent? Structured output gotchas? | `references/agents.md` (addendum) | `sam-agent-design` (full guide) |
| How to build a workflow? Deployment gotchas? | `references/workflows.md` (addendum) | `sam-workflow-design` (full guide) |
| How to create Python tools? STR sandbox? | `references/toolsets.md` | (none — unique) |
| How to configure HITL? Gotchas? | `references/hitl.md` (addendum) | `sam-agent-design` HIL section |
| Event mesh entrypoint? Event-driven trigger? | `references/entrypoints.md` | (none — unique) |
| Evals? Datasets? Evaluators? HITL workaround? | `references/evals.md` | (none — unique) |
| Deploy? sam config plan/apply? Cache? | `references/deploy.md` | `sam-build-apply` (tool) |
| Testing pyramid? Deterministic vs eval? | `references/testing.md` | `sam-test-harness` (tool) |
| sam CLI commands? Flags? | `references/sam-cli.md` | (none — unique) |

**Addendum** references cover real-world gotchas that the built-in skills don't document.
Read the built-in skill first for the full design guide, then our addendum for deployment pitfalls.

## Delegation

For topics outside Agent Mesh agent/workflow development:
- **Topic design** → use `solace-topic-best-practices` skill
- **Queue/subscription management** → use Broker MCP tools
- **Event/schema design** → use Event Portal MCP tools
- **Messaging app code (JCSMP/Python)** → use `solace-application-development` skill

## Invariants

1. All patterns verified against Solace Agent Mesh v2.588.1 (desktop app, Nov 2026)
2. Content sourced from real build experience (docs/constitution.md + docs/setup-log.md)
3. When in doubt, verify against live docs: `WebFetch` from docs.solace.com
4. Never hardcode versions — check `sam --version` and `sam config schema show <kind>`