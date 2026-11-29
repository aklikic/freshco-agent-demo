# Agents — Gotchas & Addendum

> For agent design patterns (5-section prompt, interactive vs autonomous, tool selection),
> see the built-in `sam-agent-design` skill in the Agent Mesh desktop app.
> This reference covers the deployment gotchas you'll hit that the built-in skill doesn't document.

## Structured output — the #1 workflow gotcha

The built-in skill documents `output_schema` on agents. **But in declarative config,
there is NO `outputSchema` field on `kind: agent`.** Structured output is configured
per-node on the **workflow**, not the agent:

```yaml
# On the WORKFLOW NODE, not the agent YAML:
- id: my_node
  type: agent
  agent_name: my-agent
  output_schema_override:
    type: object
    properties:
      severity: { type: string, enum: ["low", "medium", "high"] }
    required: ["severity"]
  validation_max_retries: 2
```

Without this, agents return free text and `{{node.output.field}}` refs fail.

## Model config — example with Gemini (adapt for your provider)

```yaml
# Gemini example
kind: model
name: gemini-pro
spec:
  modelType: chat
  provider: google-gemini
  modelName: gemini-2.5-pro
  apiBase: https://generativelanguage.googleapis.com/v1beta
  authConfig:
    api_key: ${GEMINI_API_KEY}
```

Agent Mesh supports multiple LLM providers: Gemini, OpenAI, Anthropic, AWS Bedrock,
Azure OpenAI. Adapt `provider`, `modelName`, `apiBase`, and `authConfig` for your choice.
Configure API keys in the desktop app Models UI (more reliable than YAML).
`sam config schema example model` shows the base structure.

## Agent config — minimal pattern
```yaml
kind: agent
name: my-agent
description: "Min 10 chars"
spec:
  systemPrompt: |
    For workflow nodes: "You operate autonomously. Do not ask for clarification."
  modelProvider:
    - my-model
  toolsets:
    - my-toolset
```