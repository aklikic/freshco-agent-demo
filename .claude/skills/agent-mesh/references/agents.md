# Agents

## Config pattern
```yaml
kind: agent
name: my-agent
description: "Min 10 chars"
spec:
  systemPrompt: |
    Five-section instruction: role, expertise, behavior, constraints, skill references.
    For workflow nodes: "You operate autonomously. Do not ask for clarification."
  modelProvider:
    - my-model           # must match a configured model name
  toolsets:
    - my-toolset         # references toolset by name
```

## System prompt — 5-section pattern
1. **Role and Identity** — who the agent is, 1-3 sentences
2. **Core Expertise** — what it knows deeply
3. **Behavioral Guidelines** — how to approach work, when to use which tools
4. **Constraints** — what NOT to do, boundaries
5. **Skill References** — available skills and when to load each

## Structured output
- Agents return **free text by default** — the LLM decides the format
- For workflow nodes: use `output_schema_override` on the **workflow node**, NOT the agent YAML
- The agent `kind: agent` config does NOT have an `outputSchema` field
- Always pair with `validation_max_retries: 2`
- Use `enum` for categorical fields

```yaml
# On the WORKFLOW NODE, not the agent YAML:
- id: my_node
  type: agent
  agent_name: my-agent
  output_schema_override:
    type: object
    properties:
      severity: { type: string, enum: ["low", "medium", "high"] }
      items: { type: array }
    required: ["severity", "items"]
  validation_max_retries: 2
```

## Model config
```yaml
kind: model
name: gemini-pro
spec:
  modelType: chat
  provider: google-gemini
  modelName: gemini-2.5-pro
  apiBase: https://generativelanguage.googleapis.com/v1beta  # REQUIRED
  authConfig:
    api_key: ${GEMINI_API_KEY}      # or configure in desktop app Models UI
```

## Gotchas
- `modelProvider` references model by name — model must exist with valid API key
- Configure API keys in desktop app Models UI (more reliable than YAML)
- `authConfig.api_key: ${VAR}` resolves at apply time, not runtime