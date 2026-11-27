# Run the FreshCo Demo

> Instructions for the harness. Follow these steps in order.
> Stop at each 🔒 gate and confirm with the user before proceeding.

## Platform

This demo was built on macOS. Key paths differ by platform:

| | macOS | Windows | Linux |
|---|-------|---------|-------|
| sam CLI | `/Applications/Solace Agent Mesh.app/Contents/MacOS/sam-desktop` | `%LocalAppData%\Programs\sam\sam-desktop.exe` | `~/.local/bin/sam-desktop` |
| STR cache | `~/Library/Application Support/sam/` | `%AppData%\sam\` | `~/.config/sam/` |

---

## Step 1: Check prerequisites

Check what's already installed. Only install what's missing.

```bash
sam --version 2>/dev/null || echo "MISSING: Agent Mesh desktop app"
python3 --version 2>/dev/null || echo "MISSING: Python 3"
go version 2>/dev/null || echo "MISSING: Go (needed for Broker MCP)"
uvx --version 2>/dev/null || echo "MISSING: uv (needed for EP MCP)"
```

Install missing dependencies:
- Agent Mesh: `curl -fsSL https://raw.githubusercontent.com/SolaceProducts/solace-agent-mesh/main/install/install.sh | sh`
- Python deps: `pip install paho-mqtt python-dotenv pyyaml`
- Broker MCP: `go install github.com/SolaceProducts/solace-broker-mcp/cmd/server@latest`
- uv: `curl -LsSf https://astral.sh/uv/install.sh | sh`

🔒 **Gate: confirm all tools installed.** Run the check commands again — all should pass.

---

## Step 2: Solace Cloud account + broker

Check if `.env` exists and already has valid credentials:
```bash
test -f .env && grep -q SOLACE_HOST .env && echo "FOUND: .env with broker credentials" || echo "MISSING: .env or broker credentials"
```
If credentials exist, skip to the MQTT test below. Otherwise:

1. **Ask the user:** "Do you have a Solace Cloud account? If not, create one at https://console.solace.cloud/login/new-account"
2. **Ask the user:** "Add your Solace Cloud API token to `.env` as `SOLACE_CLOUD_TOKEN=<your-token>` (Account → Token Management, full permissions). Don't paste tokens into chat."
3. Load the token and create the broker via REST API:
```bash
source .env
curl -s -X POST -H "Authorization: Bearer $SOLACE_CLOUD_TOKEN" \
  -H "Content-Type: application/json" \
  "https://api.solace.cloud/api/v0/services" \
  -d '{"name":"freshco-demo","serviceTypeId":"developer","serviceClassId":"developer","datacenterId":"aks-westeurope","adminState":"start"}'
```
4. Wait for broker to be ready, extract connection details, write to `.env`
5. Test MQTT connectivity:
```bash
python3 -c "
import ssl, paho.mqtt.client as mqtt, time
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.username_pw_set('$SOLACE_USERNAME', '$SOLACE_PASSWORD')
client.tls_set(cert_reqs=ssl.CERT_REQUIRED)
client.connect('$SOLACE_HOST', 8883, 10)
client.loop_start(); time.sleep(3)
print('MQTT connection OK')
client.disconnect()
"
```

🔒 **Gate: confirm broker reachable.** MQTT test should print "OK".

---

## Step 3: Configure MCP servers

Check if MCP servers are already configured:
```bash
test -f .mcp.json && grep -q solace-broker .mcp.json && echo "FOUND: Broker MCP in .mcp.json" || echo "MISSING: Broker MCP config"
test -f .mcp.json && grep -q solace-event-portal .mcp.json && echo "FOUND: EP MCP in .mcp.json" || echo "MISSING: EP MCP config"
curl -s http://localhost:9090/mcp 2>/dev/null && echo "RUNNING: Broker MCP" || echo "NOT RUNNING: Broker MCP"
```
Skip items that are already configured/running. Otherwise:

Start Broker MCP server:
```bash
source .env && export SOLACE_SEMP_USERNAME SOLACE_SEMP_PASSWORD && \
  CONFIG_FILE=./broker-mcp-config.yaml ~/go/bin/server &
```

Configure Claude Code MCP (if not already in `.mcp.json`):
```bash
claude mcp add solace-broker --transport http http://localhost:9090/mcp -s project
```

EP MCP uses `scripts/ep-mcp.sh` wrapper — configure in `.mcp.json`:
```json
{
  "mcpServers": {
    "solace-broker": { "type": "http", "url": "http://localhost:9090/mcp" },
    "solace-event-portal": { "type": "stdio", "command": "./scripts/ep-mcp.sh" }
  }
}
```

**Note:** Claude Code needs to restart to pick up MCP changes.

🔒 **Gate: confirm MCP servers respond.** Test with Broker MCP `list-queues` and EP MCP `getApplicationDomains`.

---

## Step 4: Configure Agent Mesh

Check if Agent Mesh is already configured:
```bash
sam --version 2>/dev/null && echo "FOUND: Agent Mesh" || echo "MISSING: Agent Mesh"
test -f ~/Library/Application\ Support/sam/.env && echo "FOUND: Agent Mesh env" || echo "MISSING: Agent Mesh env"
```
If Agent Mesh is already configured and running, skip to the gate. Otherwise:

1. **Ask the user:** "Open the Agent Mesh desktop app and configure your Gemini API key in Models UI"
2. Add `FRESHCO_DB_PATH` to Agent Mesh env (only if using non-stubbed tools):
```bash
echo "FRESHCO_DB_PATH=$(pwd)/data/freshco.db" >> ~/Library/Application\ Support/sam/.env
```

🔒 **Gate: confirm Agent Mesh works.** `sam --version` should return a version.

---

## Step 5: Deploy infrastructure + agents

Check if already deployed:
```bash
# Check queues exist
source .env 2>/dev/null && curl -s -u "$SOLACE_SEMP_USERNAME:$SOLACE_SEMP_PASSWORD" \
  "$SOLACE_SEMP_URL/SEMP/v2/config/msgVpns/$SOLACE_VPN/queues?select=queueName" 2>/dev/null | \
  grep -q "q.storeops.delays" && echo "FOUND: queues" || echo "MISSING: queues"
# Check agents deployed
sam config list 2>/dev/null | grep -q "impact-agent" && echo "FOUND: agents" || echo "MISSING: agents"
```
Skip items that are already deployed. Otherwise:

```bash
# Create queues
set -a && source .env && set +a && bash infra/queues.sh

# Deploy Agent Mesh config
cd mesh && sam config apply
```

🔒 **Gate: confirm deployment.** All agents deployed, workflow deployed, entrypoint deployed.
Run `scripts/verify-infra.sh` to check queues.

---

## Step 6: Run demo scenarios

### Scenario 1: High severity (main demo)
```bash
python3 simulator/truck_delay.py --shipment SHP-DEMO-001
```
**Verify:** Activities shows workflow: ImpactAgent → severity=high → ReplenishmentAgent → ApprovalAgent → publish.
Tell user: "Check Activities in the desktop app (uncheck 'Show my sessions only')."

### Scenario 2: Low severity
```bash
python3 simulator/truck_delay.py --shipment SHP-DEMO-002 --delay 30 --skus NL-BEER-010 NL-SOAP-005
```
**Verify:** Workflow takes low path. No transfer published.

### Scenario 3: HITL approve
```bash
sam task send --insecure --hil-auto-approve --agent approval-agent \
  'Approve: {"transferId":"TRF-DEMO","storeId":"042","sourceStoreId":"017","totalCost":65.60,"severity":"high","items":[{"sku":"NL-MILK-001","quantity":40,"unitCost":0.89}]}'
```
**Verify:** `decision: approved, decidedBy: regional_mgr_nl`

### Scenario 4: HITL deny
```bash
sam task send --insecure --agent approval-agent \
  'Approve: {"transferId":"TRF-DEMO-2","storeId":"042","sourceStoreId":"017","totalCost":65.60,"severity":"high","items":[{"sku":"NL-MILK-001","quantity":40,"unitCost":0.89}]}'
```
Blocks → run the `--hil-deny` command it prints.
**Verify:** `decision: denied, decidedBy: human`

### Scenario 5: Eval
```bash
sam eval run stockout-regression --insecure --url http://localhost:8800
```
**Verify:** 5/5 pass, 100% excellent.

### Scenario 6: WMS deduplication
```bash
python3 wms/consumer.py &
# Publish same transferId twice — second should be deduplicated
```
**Verify:** `[TRANSFER]` logged once, `[DEDUP]` logged for the duplicate.

🔒 **Gate: confirm all scenarios pass.** Report results to user.
