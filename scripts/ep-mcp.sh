#!/bin/bash
# Wrapper that sources .env and launches the EP MCP server with the current token.
# This way .env is the single source of truth for SOLACE_CLOUD_TOKEN.
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Source .env from project root
if [ -f "$PROJECT_DIR/.env" ]; then
  set -a
  source "$PROJECT_DIR/.env"
  set +a
fi

export SOLACE_API_TOKEN="${SOLACE_EP_TOKEN}"
exec ~/.local/bin/uvx --from solace-event-portal-designer-mcp solace-ep-designer-mcp
