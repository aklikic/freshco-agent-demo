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

| Question | Read this reference |
|----------|-------------------|
| How to structure a config repo? Directory layout? Manifest? | `references/project-structure.md` |
| How to write an agent? System prompt? Structured output? | `references/agents.md` |
| How to build a workflow? Node types? Switch? Error handling? | `references/workflows.md` |
| How to create Python tools? sam-tool-sdk? STR sandbox? | `references/toolsets.md` |
| How to configure HITL? Approval cards? Testing approve/deny? | `references/hitl.md` |
| How to set up an event mesh entrypoint? Event-driven trigger? | `references/entrypoints.md` |
| How to run evals? Datasets? Evaluators? Experiments? | `references/evals.md` |
| How to deploy? sam config plan/apply? Cache management? | `references/deploy.md` |
| How to test? Testing pyramid? Deterministic vs eval? | `references/testing.md` |
| sam CLI commands? Flags? Expected output? | `references/sam-cli.md` |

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