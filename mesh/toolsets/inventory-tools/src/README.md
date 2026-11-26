# inventory-tools

Scaffolded by `sam toolset init` (SAM CLI version 2.588.1).

## Authoring

To have your AI coding assistant write the tool with the correct
`sam-tool-sdk` API, install the Agent Mesh authoring skills once at your
repo root:

```bash
sam ai-assistance skill install                 # OpenAI Codex CLI
sam ai-assistance skill install --target claude # Claude Code
```

Then edit the tool source under `src/` (the `__main__.py` file),
replacing the scaffolded `greet` example with your tool.

## Local development

```bash
python -m venv .venv
.venv/bin/pip install -e .
.venv/bin/python -m inventory_tools --schema | jq .
```

The Python `sam-tool-sdk` dependency resolves from PyPI through
`pyproject.toml`. IDE autocomplete, REPL testing, and unit tests all
work through the venv.

## Build for deployment

```bash
./build.sh
```

Honors `SAM_TOOL_TARGET_OS` and `SAM_TOOL_TARGET_ARCH` (defaults
linux/arm64) so the wheel install resolves for the deployed STR target.
Override on the command line for other deployment platforms. Produces an
AWS-Lambda-Layer-style bundle:

```
dist/<os>-<arch>/
  manifest.yaml
  python/
    bin/inventory-tools                    # console-script entry point
    inventory_tools/                       # this tool's code
    sam_tool_sdk/                # SDK, vendored by pip
    pydantic/, ...               # transitive deps
```

`sam config apply` packages and uploads this dist directory.

## Layout

```
toolsets/inventory-tools.yaml            # kind: toolset metadata header
toolsets/inventory-tools/
  src/                             # this directory
    src/inventory_tools/                  # tool source (`tool_cli(greet)` lives here)
    pyproject.toml                 # depends on sam-tool-sdk from PyPI
    build.sh / .bat                # cross-platform build scripts
    manifest.yaml                  # STR registration
  dist/<os>-<arch>/                # build output (gitignored)
```
