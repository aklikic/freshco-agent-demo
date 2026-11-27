# Human-in-the-Loop (HITL)

## Configuration
Configure via `toolsetConfigs` on the **agent YAML**:
```yaml
# agents/my-agent.yaml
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
          show_args: true
```

Use **unprefixed** tool name (`submit_transfer`, not `transfer-tools__submit_transfer`).

## HITL requires an interactive user session
| Trigger | HITL works? |
|---------|------------|
| Desktop app chat | **Yes** — approval card in conversation |
| CLI `sam task send` | **Yes** — blocks, shows approve/deny commands |
| Orchestrator → workflow | **Yes** — same user session |
| Event mesh entrypoint | **No** — background, system:default, no session |

For event-driven + HITL: use Slack/Teams entrypoint (interactive session).

## Testing
```bash
# Approve (single command):
sam task send --insecure --hil-auto-approve --agent my-agent "prompt"

# Deny (2-step):
sam task send --insecure --agent my-agent "prompt"
# → blocks, saves request file
sam task send --insecure --hil-deny /path/to/hil_request_....json

# Approve (2-step):
sam task send --insecure --hil-approve /path/to/hil_request_....json
```

## HITL in eval
- HITL nodes fail immediately: "A node asked for human input"
- **Workaround:** separate eval agent (no toolset) + eval workflow + eval experiment
- Eval agent returns hardcoded "approved" without calling any tools

## Known issue: HITL config is sticky
- `toolsetConfigs.hil` persists on the platform after clearing from YAML
- Leaks across agents sharing the same toolset (platform bug)
- Workaround: deploy eval agents BEFORE setting HITL, or use separate toolset

## Gotchas
- HITL only works on **agent** tool calls — workflow `type: tool` nodes bypass it
- Route approval tools through `type: agent` workflow nodes
- Agent may retry after denial — tune prompt: "if denied, return denied immediately"
- Toolset YAML `spec.config.hil` didn't work in desktop — use agent `toolsetConfigs`