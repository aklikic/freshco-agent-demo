# Run the FreshCo Demo

> Instructions for the harness. Follow these steps in order.
> Stop at each 🔒 gate and confirm with the user before proceeding.
>
> **First, ask the user:** "Which scenario do you want to run?"
> - **All** — setup + all 3 scenarios
> - **Scenario 1** — medium severity, auto-approve (E2E flow)
> - **Scenario 2** — high severity, HITL approval (approve + deny)
> - **Scenario 3** — tests + evals (regression blocking)
> - **Just setup** — prerequisites + deploy, no demo
>
> If already set up, skip to the requested scenario.

## Platform

Commands below are for **macOS/Linux**. On Windows, adapt paths from the table below.
The harness should detect the platform and adjust commands accordingly.

| | macOS | Windows | Linux |
|---|-------|---------|-------|
| sam CLI | `/Applications/Solace Agent Mesh.app/Contents/MacOS/sam-desktop` | `%LocalAppData%\Programs\sam\sam-desktop.exe` | `~/.local/bin/sam-desktop` |
| STR cache | `~/Library/Application Support/sam/` | `%AppData%\sam\` | `~/.config/sam/` |

---

## Setup

> Each step checks existing state. Skip what's already done.

### Step 1: Check prerequisites

```bash
sam --version 2>/dev/null || \
  /Applications/Solace\ Agent\ Mesh.app/Contents/MacOS/sam-desktop --version 2>/dev/null || \
  echo "MISSING: Agent Mesh desktop app"
python3 --version 2>/dev/null || echo "MISSING: Python 3"
go version 2>/dev/null || echo "MISSING: Go (needed for Broker MCP)"
uvx --version 2>/dev/null || echo "MISSING: uv (needed for EP MCP)"
```

If `sam` is not on PATH but the desktop app is installed, create an alias:
```bash
alias sam='/Applications/Solace Agent Mesh.app/Contents/MacOS/sam-desktop'
```

Install missing dependencies:
- Agent Mesh: `curl -fsSL https://raw.githubusercontent.com/SolaceProducts/solace-agent-mesh/main/install/install.sh | sh`
- Python deps: `pip install paho-mqtt python-dotenv pyyaml`
- Broker MCP: `go install github.com/SolaceProducts/solace-broker-mcp/cmd/server@latest`
- uv: `curl -LsSf https://astral.sh/uv/install.sh | sh`

🔒 **Gate: confirm all tools installed.**

### Step 2: Solace Cloud account + broker

```bash
test -f .env && grep -q SOLACE_HOST .env && echo "FOUND: .env with broker credentials" || echo "MISSING: .env or broker credentials"
```
If credentials exist, skip to the MQTT test. Otherwise:

1. **Ask the user:** "Do you have a Solace Cloud account? If not, create one at https://console.solace.cloud/login/new-account"
2. **Ask the user:** "Add your Solace Cloud API token to `.env` as `SOLACE_CLOUD_TOKEN=<your-token>` (Account → Token Management, full permissions). Don't paste tokens into chat."
3. Load the token and create the broker:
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
source .env && python3 -c "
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

### Step 3: Configure MCP servers

```bash
test -f .mcp.json && grep -q solace-broker .mcp.json && echo "FOUND: Broker MCP" || echo "MISSING: Broker MCP"
curl -s http://localhost:9090/mcp 2>/dev/null && echo "RUNNING: Broker MCP" || echo "NOT RUNNING: Broker MCP"
```

If not configured/running:
```bash
# Start Broker MCP
source .env && export SOLACE_SEMP_USERNAME SOLACE_SEMP_PASSWORD && \
  CONFIG_FILE=./broker-mcp-config.yaml ~/go/bin/server &

# Configure Claude Code MCP
claude mcp add solace-broker --transport http http://localhost:9090/mcp -s project
```

**Note:** Claude Code needs to restart to pick up MCP changes.

🔒 **Gate: confirm MCP servers respond.**

### Step 4: Configure Agent Mesh

```bash
(sam --version 2>/dev/null || /Applications/Solace\ Agent\ Mesh.app/Contents/MacOS/sam-desktop --version 2>/dev/null) && echo "FOUND: Agent Mesh" || echo "MISSING: Agent Mesh"
```

If not configured:
1. **Ask the user:** "Open the Agent Mesh desktop app and configure your Gemini API key in Models UI"

🔒 **Gate: confirm Agent Mesh works.**

### Step 5: Deploy infrastructure + agents

```bash
source .env 2>/dev/null && curl -s -u "$SOLACE_SEMP_USERNAME:$SOLACE_SEMP_PASSWORD" \
  "$SOLACE_SEMP_URL/SEMP/v2/config/msgVpns/$SOLACE_VPN/queues?select=queueName" 2>/dev/null | \
  grep -q "q.storeops.delays" && echo "FOUND: queues" || echo "MISSING: queues"
sam config list 2>/dev/null | grep -q "impact-agent" && echo "FOUND: agents" || echo "MISSING: agents"
```

If not deployed:
```bash
set -a && source .env && set +a && bash infra/queues.sh

# Deploy Agent Mesh config (--env-file loads root .env for broker credentials)
cd mesh && sam config apply --env-file ../.env
```

🔒 **Gate: confirm deployment.** Run `scripts/verify-infra.sh` to check queues.

---

## Scenario 1: Medium severity — auto-approve

> **What it shows:** End-to-end event-driven flow. Truck delayed, agents assess medium risk,
> transfer auto-approved without human intervention. Fan-out to multiple queues.

### Before running

**Tell the user to open:**
1. **Solace Cloud → Cluster Manager → your broker → Manage → Queues** — watch message counts change across 3 queues
2. **Solace Cloud → Try Me!** (left sidebar) — to see message payloads in real-time:
   - On the **Subscriber** side (right panel), enter the broker password in **Client Password**
   - Click **Connect**
   - In **Topic Subscriber**, enter `logistics/shipment/delayed/>` and click **Subscribe**
   - Ignore the "Bind to an endpoint" section at the bottom (the `try-me-queue` error is harmless — we're using direct topic subscription, not queue binding)
3. **Agent Mesh Desktop App** → Activities — uncheck "Show my sessions only"

### Run

```bash
python3 simulator/truck_delay.py --shipment SHP-DEMO-002 --delay 30 --skus NL-BEER-010 NL-SOAP-005
```

### Verify together with the user

**In Solace Cloud → Try Me! (Subscriber):**
- [ ] Full JSON payload visible (shipmentId, storeId, delayMinutes, skusOnBoard)

**In Solace Cloud → Queues:**
- [ ] `q.storeops.delays` — **0 messages** (expected: the entrypoint consumed the message and triggered the workflow)
- [ ] `q.analytics.delays` — **1 message queued** (fan-out copy, no consumer attached)
- [ ] `q.audit.all` — **messages queued** (fan-out copy, catches everything via `>` subscription)

> **Why the difference?** The topic `logistics/shipment/delayed/>` fans out to all 3 queues,
> but only `q.storeops.delays` has a consumer (our entrypoint). The other queues retain messages
> until a consumer drains them — this is exactly how pub/sub fan-out works in production.
> The queue browser shows metadata only (no payload) — use Try Me! to see message content.

**In Agent Mesh Desktop App:**
- [ ] Activities: workflow trace visible
- [ ] ImpactAgent assessed → severity = medium
- [ ] ReplenishmentAgent proposed transfer
- [ ] Transfer auto-approved (no approval card — medium severity skips HITL)

🔒 **Gate:** Ask the user: "Did you see the fan-out in Cloud Console and the auto-approval in the Desktop App?"

---

## Scenario 2: High severity — HITL approval

> **What it shows:** High-risk delay triggers human-in-the-loop approval.
> Show both approve and deny paths.

### Before running

**Tell the user to keep open:**
1. **Agent Mesh Desktop App** → Activities

### Run — approve path

```bash
sam task send --insecure --agent approval-agent \
  'Approve: {"transferId":"TRF-DEMO","storeId":"042","sourceStoreId":"017","totalCost":65.60,"severity":"high","items":[{"sku":"NL-MILK-001","quantity":40,"unitCost":0.89}]}'
```

**Tell the user:** "An approval card should appear in the desktop app. Click **approve**."

**Verify together:**
- [ ] Approval card appears with transfer details (store, cost, items)
- [ ] User clicks approve
- [ ] Result: `decision: approved, decidedBy: regional_mgr_nl`

### Run — deny path

```bash
sam task send --insecure --agent approval-agent \
  'Approve: {"transferId":"TRF-DEMO-2","storeId":"042","sourceStoreId":"017","totalCost":65.60,"severity":"high","items":[{"sku":"NL-MILK-001","quantity":40,"unitCost":0.89}]}'
```

**Tell the user:** "This time, click **deny**."

The command blocks → run the `--hil-deny` command it prints.

**Verify together:**
- [ ] User clicks deny
- [ ] Result: `decision: denied, decidedBy: human`
- [ ] No transfer executed

🔒 **Gate:** Ask the user: "Did approve and deny both work as expected?"

---

## Scenario 3: Tests + evals

> **What it shows:** Quality gate. Evals pass, then we break a prompt to show
> regression blocking, then fix it to show recovery.

### Before running

**Tell the user:** "Watch the terminal — this runs the eval suite against all severity paths."

### Run — eval passes

```bash
sam eval run stockout-regression --insecure --url http://localhost:8800
```

**Verify together:**
- [ ] All test cases pass
- [ ] Each severity path tested (high, medium, low)

### Run — break a prompt to show regression blocking

Intentionally modify an agent prompt to introduce a regression (e.g., change the
ImpactAgent system prompt to always return "low" severity).

Re-run eval:
```bash
sam eval run stockout-regression --insecure --url http://localhost:8800
```

**Verify together:**
- [ ] Eval fails — regression detected
- [ ] This would block deployment in a CI pipeline

### Run — fix and re-run

Revert the prompt change. Re-run eval:
```bash
sam eval run stockout-regression --insecure --url http://localhost:8800
```

**Verify together:**
- [ ] Eval passes again
- [ ] Safe to deploy

🔒 **Gate:** Ask the user: "Did you see the eval catch the regression and pass after the fix?"

---

## After the demo

Report results to the user:

| Scenario | What we showed | Status |
|----------|---------------|--------|
| 1. Medium severity | Fan-out + auto-approve | |
| 2a. High severity — approve | HITL approval card → approved | |
| 2b. High severity — deny | HITL approval card → denied | |
| 3a. Eval passes | All severity paths pass | |
| 3b. Eval regression | Broken prompt → eval fails | |
| 3c. Eval recovery | Fixed prompt → eval passes | |
