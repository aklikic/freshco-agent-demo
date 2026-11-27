#!/bin/bash
# Verify infrastructure criteria: F6, F7, F8, Q1, Q2, Q3
# Run: source .env && bash scripts/verify-infra.sh
set -euo pipefail

: "${SOLACE_SEMP_URL:?Missing SOLACE_SEMP_URL}"
: "${SOLACE_SEMP_USERNAME:?Missing SOLACE_SEMP_USERNAME}"
: "${SOLACE_SEMP_PASSWORD:?Missing SOLACE_SEMP_PASSWORD}"
: "${SOLACE_VPN:?Missing SOLACE_VPN}"

SEMP="${SOLACE_SEMP_URL}/SEMP/v2/monitor/msgVpns/${SOLACE_VPN}"
AUTH="-u ${SOLACE_SEMP_USERNAME}:${SOLACE_SEMP_PASSWORD}"

echo "=== Infrastructure Verification ==="
echo ""

# F7: Fan-out — check all 3 queues have messages
echo "--- F7: Fan-out ---"
for q in q.storeops.delays q.analytics.delays q.audit.all; do
  count=$(curl -s $AUTH "$SEMP/queues/$q" | python3 -c "import sys,json; print(json.load(sys.stdin)['data'].get('spooledMsgCount',0))")
  echo "  $q: spooledMsgCount=$count"
done
echo ""

# Check queue configs
echo "--- Q3: Partitioned queue config ---"
curl -s $AUTH "$SEMP/queues/q.wms.transfers" | python3 -c "
import sys, json
d = json.load(sys.stdin)['data']
print(f'  partitionCount: {d.get(\"partitionCount\", \"?\")}')
print(f'  maxRedeliveryCount: {d.get(\"maxRedeliveryCount\", \"?\")}')
print(f'  maxTtl: {d.get(\"maxTtl\", \"?\")} ms ({d.get(\"maxTtl\",0)/1000/60:.0f} min)')
print(f'  respectTtlEnabled: {d.get(\"respectTtlEnabled\", \"?\")}')
print(f'  deadMsgQueue: {d.get(\"deadMsgQueue\", \"?\")}')
"
echo ""

# Check DMQ exists
echo "--- Q1: DMQ exists ---"
curl -s $AUTH "$SEMP/queues/q.wms.transfers.dmq" | python3 -c "
import sys, json
d = json.load(sys.stdin)['data']
print(f'  q.wms.transfers.dmq: exists, spooledMsgCount={d.get(\"spooledMsgCount\", \"?\")}')
"
echo ""

# Check subscriptions
echo "--- Topic subscriptions ---"
for q in q.storeops.delays q.analytics.delays q.audit.all q.wms.transfers; do
  subs=$(curl -s $AUTH "$SEMP/queues/$q/subscriptions" | python3 -c "
import sys, json
d = json.load(sys.stdin)
subs = [s.get('subscriptionTopic','?') for s in d.get('data',[])]
print(', '.join(subs) if subs else '(none)')
")
  echo "  $q: $subs"
done
echo ""

# Check entrypoint binding
echo "--- Entrypoint binding ---"
binds=$(curl -s $AUTH "$SEMP/queues/q.storeops.delays" | python3 -c "
import sys, json
d = json.load(sys.stdin)['data']
print(f'bindCount={d.get(\"bindCount\",\"?\")}')
")
echo "  q.storeops.delays: $binds (should be >0 if entrypoint is running)"
echo ""

echo "=== Done ==="
