# Event Mesh Entrypoints

## Config pattern
```yaml
kind: entrypoint
name: my-trigger
description: "Min 10 chars"
spec:
  type: event_mesh
  values:
    broker_url: "tcps://broker.example.com:55443"
    broker_vpn: "my-vpn"
    broker_username: "my-user"
    broker_password: "${MY_BROKER_PASSWORD}"
    tls_skip_verify: "false"
    event_rules:
      - name: my_rule
        existingQueueName: "q.my.queue"       # pre-provisioned queue (recommended)
        messageFormat: json
        targetWorkflowName: my-workflow       # or targetAgent: my-agent
        inputExpression: "input.payload:"     # delivers payload to workflow
        acknowledgmentPolicy:
          mode: on_completion                 # ack after workflow succeeds
          timeoutSeconds: 600
          onFailure:
            action: nack                      # redelivery on failure
            nackOutcome: failed
```

## Key fields
| Field | Purpose |
|-------|---------|
| `existingQueueName` | Bind to pre-provisioned queue (you control config). Mutually exclusive with `subscriptions`. |
| `subscriptions` | Let entrypoint create its own queue with these topic subs. Mutually exclusive with `existingQueueName`. |
| `targetWorkflowName` | Route to a workflow. Use `inputExpression` for input. |
| `targetAgent` | Route to an agent. Use `promptTemplate` for prompt. |
| `inputExpression` | For workflows. `"input.payload:"` delivers the JSON payload. |
| `promptTemplate` | For agents. `{payload}` expands to full payload. |

## Workflow input_schema requirement
Without `input_schema` on the workflow: JSON payload → `workflow.input.text` (string).
With `input_schema` matching payload fields: → `workflow.input.fieldName` (structured).

**Always declare input_schema on event-driven workflows.**

## Identity
- Entrypoint-triggered tasks run as `system:default`, not the logged-in user
- Desktop app Activities: uncheck "Show my sessions only" to see entrypoint tasks

## Gotchas
- `existingQueueName` recommended over `subscriptions` — you control queue config (DMQ, TTL, partitions)
- Entrypoint-triggered workflows can't do HITL (no interactive session)
- Password via `${VAR}` from environment — never hardcode