# Run the FreshCo Demo

> Instructions for the harness. Read this file when asked to set up or run the demo.

### Platform notes

This demo was built and tested on **macOS (Apple Silicon)**. Key differences on other platforms:

| | macOS | Windows | Linux |
|---|-------|---------|-------|
| Agent Mesh install | `curl \| sh` → DMG | PowerShell: `irm ... \| iex` | `curl \| sh` (experimental) |
| sam CLI path | `/Applications/Solace Agent Mesh.app/Contents/MacOS/sam-desktop` | `%LocalAppData%\Programs\sam\sam-desktop.exe` | `~/.local/bin/sam-desktop` |
| STR cache | `~/Library/Application Support/sam/` | `%AppData%\sam\` | `~/.config/sam/` |
| Go binary | `~/go/bin/server` | `%GOPATH%\bin\server.exe` | `~/go/bin/server` |
| Shell scripts | `bash scripts/*.sh` | Use Git Bash or WSL | `bash scripts/*.sh` |

The Agent Mesh desktop app works on all three platforms. The Solace Cloud broker and
MCP servers are platform-independent. Python code and mesh/ YAML configs work everywhere.

## Phase 1: Install dependencies

```bash
# Agent Mesh desktop app
curl -fsSL https://raw.githubusercontent.com/SolaceProducts/solace-agent-mesh/main/install/install.sh | sh

# Python dependencies
pip install paho-mqtt python-dotenv pyyaml

# Broker MCP server (requires Go)
go install github.com/SolaceProducts/solace-broker-mcp/cmd/server@latest

# Event Portal MCP (requires uv)
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## Phase 2: Configure credentials

```bash
cp .env.example .env
# Fill in:
#   SOLACE_CLOUD_TOKEN    — from Solace Cloud → Account → Token Management
#   SOLACE_EP_TOKEN       — separate token for EP MCP
#   SOLACE_HOST           — from broker Connect tab
#   SOLACE_VPN            — from broker Connect tab
#   SOLACE_USERNAME       — from broker Connect tab
#   SOLACE_PASSWORD       — from broker Connect tab
#   SOLACE_SEMP_URL       — from broker Connect tab (management)
#   SOLACE_SEMP_USERNAME  — from broker Connect tab (management)
#   SOLACE_SEMP_PASSWORD  — from broker Connect tab (management)
#   GEMINI_API_KEY        — also configure in Agent Mesh desktop app Models UI
```

**Manual steps (browser):**
1. Create Solace Cloud account: https://console.solace.cloud/login/new-account
2. Create a broker service (developer tier, EU region)
3. Create two API tokens (one for EP MCP, one for REST API)
4. Open Agent Mesh desktop app → configure Gemini API key in Models UI

## Phase 3: Start services

```bash
# Terminal 1: Broker MCP server
source .env && export SOLACE_SEMP_USERNAME SOLACE_SEMP_PASSWORD && \
  CONFIG_FILE=./broker-mcp-config.yaml ~/go/bin/server

# Terminal 2: Agent Mesh desktop app (open from Launchpad)

# Configure Claude Code MCP servers (one-time):
claude mcp add solace-broker --transport http http://localhost:9090/mcp -s project
# EP MCP: edit .mcp.json to use scripts/ep-mcp.sh wrapper (see .mcp.json example)
```

## Phase 4: Deploy infrastructure + agents

```bash
# Create queues on broker
set -a && source .env && set +a && bash infra/queues.sh

# Deploy agents, workflow, toolsets, entrypoint
cd mesh && sam config apply
```

## Phase 5: Verify

```bash
# Check infrastructure
set -a && source .env && set +a && bash scripts/verify-infra.sh

# Check agents respond
bash scripts/verify-agents.sh
```

---

## Demo scenarios

### Scenario 1: High severity — perishable at risk (the main demo)

**What happens:** milk and bread will stock out before the delayed truck arrives.
Transfer proposed from store 017 (Amsterdam West, 25 min away).

```bash
python3 simulator/truck_delay.py --shipment SHP-DEMO-001
```

**What to check:**
- Agent Mesh desktop app → Activities (uncheck "Show my sessions only")
- Workflow: ImpactAgent → severity=high → ReplenishmentAgent → ApprovalAgent → publish
- Approval card appears if triggered via desktop chat (not via entrypoint)

### Scenario 2: Low severity — no SKU at risk

**What happens:** short delay, non-perishable items only. No transfer needed.

```bash
python3 simulator/truck_delay.py --shipment SHP-DEMO-002 --delay 30 --skus NL-BEER-010 NL-SOAP-005
```

**What to check:**
- Workflow takes the low path → logs "no action needed"
- No TransferRequested published

### Scenario 3: HITL approve + deny

**What happens:** approval card appears, you approve or deny.

```bash
# Via CLI — auto-approve:
sam task send --insecure --hil-auto-approve --agent approval-agent \
  'Approve: {"transferId":"TRF-DEMO","storeId":"042","sourceStoreId":"017","totalCost":65.60,"severity":"high","items":[{"sku":"NL-MILK-001","quantity":40,"unitCost":0.89}]}'

# Via CLI — deny (2-step):
sam task send --insecure --agent approval-agent \
  'Approve: {"transferId":"TRF-DEMO-2","storeId":"042","sourceStoreId":"017","totalCost":65.60,"severity":"high","items":[{"sku":"NL-MILK-001","quantity":40,"unitCost":0.89}]}'
# → blocks, shows approve/deny commands
# → run the deny command it prints
```

**What to check:**
- Approve: `decision: approved, decidedBy: regional_mgr_nl`
- Deny: `decision: denied, decidedBy: human, reason: transfer_denied_by_approver`

### Scenario 4: Eval regression gate

```bash
sam eval run stockout-regression --insecure --url http://localhost:8800
```

**What to check:**
- 5/5 pass, 100% excellent
- Each test case: severity classified correctly, at-risk SKUs identified

### Scenario 5: Fan-out verification

```bash
python3 simulator/truck_delay.py --shipment SHP-FANOUT
set -a && source .env && set +a && bash scripts/verify-infra.sh
```

**What to check:**
- Same event in q.storeops.delays, q.analytics.delays, q.audit.all
- spooledMsgCount incremented equally across all 3 queues

### Scenario 6: WMS consumer + deduplication

```bash
# Terminal: start WMS consumer
python3 wms/consumer.py

# Another terminal: publish a TransferRequested
python3 -c "
import ssl, json, time, os
import paho.mqtt.client as mqtt
from dotenv import load_dotenv
load_dotenv('.env')
payload = {'transferId':'TRF-DEDUP','storeId':'042','country':'NL','sourceStoreId':'017',
  'items':[{'sku':'NL-MILK-001','quantity':40,'unitCost':0.89}],'totalCost':35.60}
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id='test-pub')
client.username_pw_set(os.environ['SOLACE_USERNAME'], os.environ['SOLACE_PASSWORD'])
client.tls_set(cert_reqs=ssl.CERT_REQUIRED)
client.connect(os.environ['SOLACE_HOST'], 8883, 10)
client.loop_start(); time.sleep(2)
topic = 'store/transfer/requested/NL/042/TRF-DEDUP'
client.publish(topic, json.dumps(payload), qos=1).wait_for_publish()
print('Published first'); time.sleep(1)
client.publish(topic, json.dumps(payload), qos=1).wait_for_publish()
print('Published duplicate')
client.disconnect()
"
```

**What to check:**
- WMS logs: `[TRANSFER] TRF-DEDUP` (processed)
- WMS logs: `[DEDUP] Transfer TRF-DEDUP already processed — skipping` (deduplicated)
- TransferCompleted published
