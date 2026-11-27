# Deploy

## Commands
```bash
sam config plan                 # validate, build toolsets, show diff (dry run)
sam config apply                # create/update/deploy resources
sam config plan --prune         # show what would be deleted
sam config apply --prune        # delete resources not in manifest
```

## Deploy sequence
```
1. Models (create/update)
2. Toolsets (upload → build → discovery must reach "ready")
3. Agents (create → deploy — requires toolsets ready)
4. Workflows (create → deploy — requires toolsets ready)
5. Entrypoints (create → deploy)
6. Datasets, evaluators, experiments (create/update)
```

## Cache management
```bash
# Clear toolset build cache
rm -rf mesh/toolsets/<name>/src/dist

# Clear STR runtime cache
rm -rf ~/Library/Application\ Support/sam/data/solace-agent-mesh/str-runtime/toolsets/<name>

# Then re-apply
sam config apply
```

## Desktop app specifics
- Platform API: `http://localhost:8800`
- STR env vars: `~/Library/Application Support/sam/.env`
- Restart app to pick up new env vars
- Built-in skills: `~/Library/Application Support/sam/data/solace-agent-mesh/str-runtime/skills/`

## Gotchas
- Run from directory containing manifest.yaml (or use -m flag)
- Discovery must reach "ready" before agent/workflow deploy
- If discovery fails: clear STR cache, re-apply
- Touch agent/workflow YAML to force re-deploy after toolset update
- `--env-file` loads after .env and overrides both it and process env