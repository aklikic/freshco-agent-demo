# Project Structure

## Config repo layout
```
mesh/
├── manifest.yaml              # name, target.url, resources
├── models/<name>.yaml         # kind: model
├── agents/<name>.yaml         # kind: agent
├── workflows/<name>.yaml      # kind: workflow
├── toolsets/
│   ├── <name>.yaml            # kind: toolset metadata header
│   └── <name>/src/            # scaffolded by: sam toolset init <name> --lang python
├── entrypoints/<name>.yaml    # kind: entrypoint
├── datasets/<name>.yaml       # kind: dataset + <name>.examples.csv sidecar
├── evaluators/<name>.yaml     # kind: evaluator
└── experiments/<name>.yaml    # kind: experiment
```

## Manifest (confirmed format)
```yaml
kind: manifest
name: my-project
description: "Description"
target:
  url: http://localhost:8800    # desktop app platform API
resources:                      # NOT "platform:" — that's for settings
  models:
    - my-model
  agents:
    - my-agent
  workflows:
    - my-workflow
  toolsets:
    - my-toolset
  entrypoints:
    - my-entrypoint
  datasets:
    - my-dataset
  evaluators:
    - my-evaluator
  experiments:
    - my-experiment
```

## Discovery commands
```bash
sam config schema layout              # show directory structure
sam config schema list                # list all kinds
sam config schema show <kind>         # show fields for a kind
sam config schema example <kind>      # generate starter YAML
```

## Gotchas
- `resources:` not `platform:` for resource lists
- Model requires `apiBase` field (not shown in example)
- `target.url: http://localhost:8800` for desktop app
- Run `sam config plan/apply` from the directory containing manifest.yaml