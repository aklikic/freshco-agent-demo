# sam CLI Reference

## Install
```bash
curl -fsSL https://raw.githubusercontent.com/SolaceProducts/solace-agent-mesh/main/install/install.sh | sh
# Binary: /Applications/Solace Agent Mesh.app/Contents/MacOS/sam-desktop
# Add alias: alias sam='"/Applications/Solace Agent Mesh.app/Contents/MacOS/sam-desktop"'
```

## Config management
```bash
sam config schema layout                    # directory structure
sam config schema list                      # all kinds
sam config schema show <kind>               # field reference
sam config schema example <kind>            # starter YAML
sam config plan                             # dry run
sam config apply                            # deploy
sam config apply --prune                    # deploy + delete removed resources
```

## Toolset management
```bash
sam toolset init <name> --lang python       # scaffold
sam toolset validate <name>                 # check schema discovery
sam toolset build-target                    # show OS/arch for binaries
```

## Task execution
```bash
sam task send --insecure "prompt"                           # to orchestrator
sam task send --insecure --agent <name> "prompt"            # to specific agent
sam task send --insecure --timeout 5m "prompt"              # with timeout
sam task send --insecure --hil-auto-approve "prompt"        # auto-approve HITL
sam task send --insecure --hil-approve <request_file>       # approve saved request
sam task send --insecure --hil-deny <request_file>          # deny saved request
sam task send --insecure --session-id <id> "follow up"      # continue session
```

## Evaluation
```bash
sam eval list --url http://localhost:8800                    # list experiments
sam eval run <experiment> --insecure --url http://localhost:8800  # run eval
```

## Common flags
| Flag | Purpose |
|------|---------|
| `--insecure` | Skip TLS / allow plain HTTP |
| `--url http://localhost:8800` | Desktop app platform URL |
| `--timeout 5m` | Override default 2m timeout |
| `--env-file <path>` | Load additional env file |
| `--no-dotenv` | Skip auto-loading .env |
| `-m <path>` | Explicit manifest path |

## Desktop app ports
- `localhost:8800` — platform API (declarative config)
- `localhost:8090` — unknown
- `localhost:57056` — internal