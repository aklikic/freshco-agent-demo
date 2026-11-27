# Workflows — Gotchas & Addendum

> For workflow design patterns (pipeline, fan-out, switch, map, loop, nested, retry, exit handlers),
> see the built-in `sam-workflow-design` skill in the Agent Mesh desktop app.
> This reference covers the deployment gotchas you'll hit that the built-in skill doesn't document.

## tools/toolsets go INSIDE appConfig

The built-in skill shows node examples but doesn't emphasize where tools/toolsets are declared:

```yaml
spec:
  appConfig:              # everything workflow-specific lives HERE
    toolsets:             # INSIDE appConfig
      - my-toolset
    tools:
      - tool_type: builtin
        tool_name: some_tool
    nodes:
      - ...
```

NOT under `spec:` directly. This silently fails — no error, tools just aren't available.

## input_schema — REQUIRED for event-driven workflows

Without `input_schema`: JSON payload → `workflow.input.text` (string).
With `input_schema`: JSON fields → `workflow.input.fieldName` (structured).

```yaml
    input_schema:
      type: object
      properties:
        shipmentId: { type: string }
        storeId: { type: string }
      required: ["shipmentId", "storeId"]
```

Template refs like `{{workflow.input.storeId}}` ONLY work with `input_schema`.

## Tool name prefixing

Toolset tools are registered as `<toolset-name>__<tool-name>` (double underscore):
```yaml
- id: publish
  type: tool
  tool_name: transfer-tools__publish_transfer_requested   # prefixed
```
Built-in tools are NOT prefixed (e.g. `log_message`).

Error message helpfully lists all registered names when you get it wrong.

## Tool input keys must match function parameter names

```yaml
input:
  proposal_json: "{{node.output}}"   # must match Python function param name exactly
```

`proposal` ≠ `proposal_json`. The SDK validates parameter names against the function signature.

## Type annotations drive validation

`param: str` rejects objects passed from workflow. Use `param: dict` for objects.

## `log_message` builtin NOT available in desktop STR

Replace with an agent node or remove. No error at deploy — fails at runtime.

## Error handling summary
```
LLM bad schema → validation_max_retries → agent retry_strategy → on_exit handler
  → workflow fails → entrypoint nacks → broker redelivery → DMQ
```
Tool nodes NEVER retry (by design).