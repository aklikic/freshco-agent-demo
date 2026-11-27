# HITL — Gotchas & Addendum

> For HITL configuration syntax (require_approval, require_approval_when, approval_message,
> show_args, timeout), see the built-in `sam-agent-design` skill section on Human-in-the-Loop.
> This reference covers the deployment gotchas you'll hit.

## Configure via toolsetConfigs on the agent YAML

The built-in skill documents `hil:` on `tools:` entries. For toolset tools deployed via
platform, use `toolsetConfigs` on the **agent YAML**:

```yaml
spec:
  toolsets:
    - my-toolset
  toolsetConfigs:
    - toolsetName: my-toolset
      hil:
        my_tool:                     # UNPREFIXED tool name
          require_approval: true
          approval_message: |
            Action: {{.param_name}}
          timeout: "10m"
```

Toolset YAML `spec.config.hil` didn't work in the desktop app — use agent `toolsetConfigs`.

## HITL requires an interactive user session

| Trigger | HITL works? |
|---------|------------|
| Desktop app chat | **Yes** |
| CLI `sam task send` | **Yes** |
| Orchestrator → workflow | **Yes** |
| Event mesh entrypoint | **No** — background, no session |

For event-driven + HITL: use Slack/Teams entrypoint (interactive session).

## Testing approve/deny

```bash
# Approve (single command):
sam task send --insecure --hil-auto-approve --agent my-agent "prompt"

# Deny (2-step):
sam task send --insecure --agent my-agent "prompt"
# → blocks, saves request file
sam task send --insecure --hil-deny /path/to/hil_request_....json
```

## Known bug: HITL config is sticky

`toolsetConfigs.hil` persists on the platform and leaks across agents sharing the same
toolset. Even after clearing from YAML, other agents still trigger HITL.

**Workaround for eval:** separate eval agent with NO toolset (returns hardcoded response).

## Agent retry on denial

When HITL denies, the agent may retry the tool call if the prompt says "MUST call."
Fix: "if submit_transfer is denied, return denied immediately — do NOT retry."