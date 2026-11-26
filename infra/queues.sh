#!/bin/bash
# Create all FreshCo demo queues via SEMP API.
# Idempotent — safe to re-run (existing queues return 400 "already exists").
#
# Usage:
#   source .env && bash infra/queues.sh
#
# Requires: SOLACE_SEMP_URL, SOLACE_SEMP_USERNAME, SOLACE_SEMP_PASSWORD, SOLACE_VPN

set -euo pipefail

: "${SOLACE_SEMP_URL:?Missing SOLACE_SEMP_URL}"
: "${SOLACE_SEMP_USERNAME:?Missing SOLACE_SEMP_USERNAME}"
: "${SOLACE_SEMP_PASSWORD:?Missing SOLACE_SEMP_PASSWORD}"
: "${SOLACE_VPN:?Missing SOLACE_VPN}"

SEMP="${SOLACE_SEMP_URL}/SEMP/v2/config/msgVpns/${SOLACE_VPN}"
AUTH="-u ${SOLACE_SEMP_USERNAME}:${SOLACE_SEMP_PASSWORD}"

create_queue() {
  local name="$1"
  shift
  local config="$*"
  echo -n "Queue ${name}... "
  local code
  code=$(curl -s -w "%{http_code}" -o /dev/null $AUTH \
    -X POST "${SEMP}/queues" \
    -H "Content-Type: application/json" \
    -d "{\"queueName\":\"${name}\",\"accessType\":\"non-exclusive\",\"ingressEnabled\":true,\"egressEnabled\":true,\"permission\":\"consume\",\"maxMsgSpoolUsage\":100${config}}")
  if [ "$code" = "200" ]; then echo "created"
  elif [ "$code" = "400" ]; then echo "exists"
  else echo "ERROR (HTTP $code)"; fi
}

add_subscription() {
  local queue="$1" topic="$2"
  echo -n "  Sub ${topic} → ${queue}... "
  local code
  code=$(curl -s -w "%{http_code}" -o /dev/null $AUTH \
    -X POST "${SEMP}/queues/${queue}/subscriptions" \
    -H "Content-Type: application/json" \
    -d "{\"subscriptionTopic\":\"${topic}\"}")
  if [ "$code" = "200" ]; then echo "created"
  elif [ "$code" = "400" ]; then echo "exists"
  else echo "ERROR (HTTP $code)"; fi
}

echo "=== Creating queues on ${SOLACE_VPN} ==="
echo ""

# DMQ (must exist before q.wms.transfers references it)
create_queue "q.wms.transfers.dmq"

# Fan-out queues
create_queue "q.storeops.delays"
create_queue "q.analytics.delays"
create_queue "q.audit.all"

# WMS queue: partitioned, DMQ, TTL 10min, max redelivery 3
create_queue "q.wms.transfers" \
  ",\"deadMsgQueue\":\"q.wms.transfers.dmq\",\"maxRedeliveryCount\":3,\"maxTtl\":600000,\"respectTtlEnabled\":true,\"partitionCount\":3"

echo ""
echo "=== Adding topic subscriptions ==="
echo ""

add_subscription "q.storeops.delays" "logistics/shipment/delayed/>"
add_subscription "q.analytics.delays" "logistics/shipment/delayed/>"
add_subscription "q.audit.all" ">"
add_subscription "q.wms.transfers" "store/transfer/requested/>"

echo ""
echo "Done. 5 queues, 4 subscriptions."
