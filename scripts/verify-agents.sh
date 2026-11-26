#!/bin/bash
# Verify agent-level criteria: A1-A6
# Run: bash scripts/verify-agents.sh
set -euo pipefail

SAM="/Applications/Solace Agent Mesh.app/Contents/MacOS/sam-desktop"
PASS=0
FAIL=0

run_test() {
  local name="$1" agent="$2" prompt="$3" expect="$4"
  echo "--- $name ---"
  result=$("$SAM" task send --insecure --agent "$agent" --timeout 3m "$prompt" 2>/dev/null | grep -v "^time=\|^Sending\|^---\|^Task completed\|^Session ID\|^Task ID\|^Output dir\|^$\|^Downloaded")

  if echo "$result" | grep -qi "$expect"; then
    echo "  PASS: found '$expect'"
    PASS=$((PASS + 1))
  else
    echo "  FAIL: expected '$expect' in output"
    echo "  Got: $(echo "$result" | head -5)"
    FAIL=$((FAIL + 1))
  fi
  echo ""
}

echo "=== Agent Verification ==="
echo ""

# A3: ImpactAgent high severity (demo scenario)
run_test "A3: ImpactAgent high severity" "impact-agent" \
  'Assess impact: {"shipmentId":"SHP-TEST-A3","storeId":"042","country":"NL","originalEta":"2026-11-26T12:00:00Z","revisedEta":"2026-11-26T15:00:00Z","delayMinutes":180,"skusOnBoard":["NL-MILK-001","NL-BREAD-002","NL-BEER-010","NL-SOAP-005"],"timestamp":"2026-11-26T09:00:00Z"}' \
  "high"

# A5: ApprovalAgent cost <= 500 (store mgr can approve)
run_test "A5: ApprovalAgent cost <= EUR 500" "approval-agent" \
  'Check approval for this transfer proposal: {"transferId":"TRF-A5","storeId":"042","sourceStoreId":"017","totalCost":400,"severity":"high","items":[{"sku":"NL-MILK-001","quantity":10,"unitCost":0.89}]}. The user role is store_manager.' \
  "can_approve"

# A6: ApprovalAgent cost > 500 (escalate)
run_test "A6: ApprovalAgent cost > EUR 500" "approval-agent" \
  'Check approval for this transfer proposal: {"transferId":"TRF-A6","storeId":"042","sourceStoreId":"017","totalCost":600,"severity":"high","items":[{"sku":"NL-MILK-001","quantity":100,"unitCost":6.00}]}. The user role is store_manager.' \
  "escalat"

# A4: ReplenishmentAgent (normal case — should find store 017)
run_test "A4: ReplenishmentAgent finds source" "replenishment-agent" \
  'Propose transfer for store 042. At-risk SKUs: [{"sku":"NL-MILK-001","productName":"Whole Milk 1L","category":"perishable","currentStock":24,"reorderPoint":10}]' \
  "017"

echo "=== Results: $PASS passed, $FAIL failed ==="
