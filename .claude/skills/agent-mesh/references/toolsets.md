# Toolsets

## Scaffolding — ALWAYS start here
```bash
sam toolset init <name> --lang python [path]
# Creates: <name>.yaml (metadata) + <name>/src/ (scaffold code)
```

## Python tool pattern (confirmed working)
```python
# src/<name>/__main__.py
from sam_tool_sdk import SandboxToolContextFacade, ToolResult, tool_cli

def my_tool(param: str, items: list[str], ctx: SandboxToolContextFacade) -> ToolResult:
    """Description shown to the LLM.
    Args:
        param: Description for the LLM.
        items: List description.
    """
    ctx.send_status("working...")
    return ToolResult.ok(json.dumps({"result": "value"}))

cli = tool_cli(my_tool)
if __name__ == "__main__":
    cli()
```

## Multiple tools in one toolset
Use separate `tool_cli()` per function. Do NOT use `provider_cli` with `DynamicToolProvider`.

```python
# __main__.py
tool_a_cli = tool_cli(tool_a)
tool_b_cli = tool_cli(tool_b)
cli = tool_a_cli  # default

# __init__.py — MUST re-export ALL cli entry points
from .__main__ import tool_a_cli, tool_b_cli
cli = tool_a_cli
```

```toml
# pyproject.toml
[project.scripts]
tool-a = "my_toolset:tool_a_cli"
tool-b = "my_toolset:tool_b_cli"
```

```yaml
# manifest.yaml
version: 1
tools:
  tool_a:
    runtime: python
    executable: python/bin/tool-a
    timeout_seconds: 60
  tool_b:
    runtime: python
    executable: python/bin/tool-b
    timeout_seconds: 60
```

## Type annotations = JSON Schema
- `param: str` → `{"type": "string"}` — rejects objects
- `param: dict` → `{"type": "object"}` — accepts objects
- `param: list[str]` → `{"type": "array", "items": {"type": "string"}}`
- Mismatch = tool invocation failure

## STR sandbox constraints
- **NO host filesystem access** — can't read files from your machine
- **NO network access** — can't call external APIs or brokers
- Tools must be self-contained (hardcoded/stub data or built-in connectors)
- `execute_sql_query` STR binary only in production/K8s STR, NOT desktop
- For production: use SQL connector (PostgreSQL/MySQL)

## Build and cache management
```bash
sam toolset validate <name>           # schema check only (no invoke)
rm -rf toolsets/<name>/src/dist       # clear build cache
rm -rf ~/Library/Application\ Support/sam/data/solace-agent-mesh/str-runtime/toolsets/<name>  # clear STR cache
sam config apply                      # rebuilds + re-uploads
```

## Gotchas
- `DynamicToolProvider.register_tool` has subclass decorator issues — use separate tool_cli
- STR cache is sticky — clear it when source changes
- Build uses SAM_TOOL_TARGET_OS/ARCH for manual builds, sam config apply sets automatically