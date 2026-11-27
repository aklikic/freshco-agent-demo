# Workflows

## Config pattern
```yaml
kind: workflow
name: my-workflow
description: "Min 10 chars"
spec:
  appConfig:
    toolsets:              # INSIDE appConfig, not spec
      - my-toolset
    tools:                 # individual tools also inside appConfig
      - tool_type: builtin
        tool_name: some_tool

    input_schema:          # REQUIRED for event-driven workflows
      type: object
      properties:
        fieldA: { type: string }
      required: ["fieldA"]

    retry_strategy:        # default for all agent nodes
      limit: 2
      retry_policy: "OnError"
      backoff: { duration: "2s", factor: 2.0, max_duration: "10s" }

    workflow_timeout: "5m"
    default_node_timeout: "2m"

    on_exit:               # error/success handlers
      on_failure: "handle_failure"
      on_success: "handle_success"

    output_mapping:
      result:
        coalesce:          # pick whichever branch ran
          - "{{path_a.output}}"
          - "{{path_b.output}}"

    nodes:
      - id: step1
        type: agent
        agent_name: my-agent
        input:
          data: "{{workflow.input}}"
```

## Node types
| Type | Purpose | Retries? |
|------|---------|----------|
| `agent` | LLM-powered step | Yes (retry_strategy) |
| `switch` | Conditional routing | N/A |
| `tool` | Direct tool call | **Never** (by design) |
| `map` | Parallel batch | Yes (enclosing node) |
| `loop` | Iterative | Yes (enclosing node) |
| `workflow` | Nested sub-workflow | Yes |
| `decision` | Decision model routing (Early Access) | No |

## Data flow
- `{{workflow.input.field}}` — original event data
- `{{node_id.output.field}}` — structured output from a node (needs output_schema_override)
- `{{workflow.error.message}}` — error message (in on_exit handlers)
- `{{workflow.status}}` — workflow status (in on_exit handlers)

## Switch (conditional routing)
```yaml
- id: route
  type: switch
  depends_on: [classify]
  cases:
    - condition: "'{{classify.output.category}}' == 'high'"
      node: high_path
  default: fallback_path

- id: high_path
  type: agent
  depends_on: [route]      # MUST include switch node
```

## Tool name prefixing
- Toolset tools: `<toolset-name>__<tool-name>` (double underscore)
- Built-in tools: no prefix (e.g. `log_message`)
- Example: `transfer-tools__publish_transfer_requested`

## Error handling chain
```
LLM returns bad schema → validation_max_retries (2 retries)
  → still fails → retry_strategy (2-3 retries with backoff)
    → still fails → on_exit.on_failure handler
      → workflow fails → entrypoint nacks → broker redelivery → DMQ
```

## Gotchas
- `tools:` and `toolsets:` go inside `appConfig:`, NOT `spec:`
- input_schema REQUIRED for event-driven workflows (without it, payload goes to workflow.input.text)
- Tool input key names MUST match function parameter names exactly
- Tool type annotations drive SDK validation: `str` ≠ `dict`
- Switch targets MUST include switch node in depends_on
- Tool nodes NEVER retry
- `log_message` builtin NOT available in desktop STR