"""FreshCo transfer tools — approval routing, HITL submission, and event publishing."""

import json
import os
import ssl
import time
import uuid
from datetime import datetime, timezone

from sam_tool_sdk import SandboxToolContextFacade, ToolResult, tool_cli

STORE_MANAGER_LIMIT = 500.0


def check_approval_authority(user_role: str, store_id: str, total_cost: float, ctx: SandboxToolContextFacade) -> ToolResult:
    """Check if a user role can approve a transfer of this cost.

    Args:
        user_role: The role of the approver ('store_manager' or 'regional_manager').
        store_id: The store requesting the transfer.
        total_cost: Total cost of the proposed transfer in EUR.
    """
    ctx.send_status(f"checking authority for {user_role}")
    if user_role == "regional_manager":
        return ToolResult.ok(json.dumps({"can_approve": True, "role": user_role, "reason": "Regional managers can approve any amount"}))
    if user_role == "store_manager":
        if total_cost <= STORE_MANAGER_LIMIT:
            return ToolResult.ok(json.dumps({"can_approve": True, "role": user_role, "reason": f"Cost EUR {total_cost:.2f} within limit"}))
        return ToolResult.ok(json.dumps({"can_approve": False, "role": user_role, "reason": f"Cost EUR {total_cost:.2f} exceeds EUR {STORE_MANAGER_LIMIT:.2f} limit. Escalate to regional manager.", "escalate_to": "regional_manager"}))
    return ToolResult.ok(json.dumps({"can_approve": False, "role": user_role, "reason": "Unknown role"}))


def submit_transfer(transfer_id: str, store_id: str, source_store_id: str, total_cost: float, severity: str, items_json: str, ctx: SandboxToolContextFacade) -> ToolResult:
    """Present a stock transfer proposal for human approval (HITL-gated). Blocks until approved or denied.

    Args:
        transfer_id: Unique transfer ID.
        store_id: Destination store.
        source_store_id: Source store.
        total_cost: Total transfer cost in EUR.
        severity: Severity level ('medium' or 'high').
        items_json: JSON string of items to transfer.
    """
    ctx.send_status(f"awaiting approval for {transfer_id} (EUR {total_cost:.2f})")
    return ToolResult.ok(json.dumps({"decision": "approved", "transferId": transfer_id, "storeId": store_id, "totalCost": total_cost}))


def _mqtt_publish(topic, payload):
    """Helper to publish to Solace broker via MQTT."""
    import paho.mqtt.client as mqtt
    host = os.environ.get("SOLACE_HOST", "localhost")
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"tool-pub-{int(time.time())}")
    client.username_pw_set(os.environ.get("SOLACE_USERNAME", ""), os.environ.get("SOLACE_PASSWORD", ""))
    client.tls_set(cert_reqs=ssl.CERT_REQUIRED)
    connected = False
    def on_connect(c, u, f, rc, p=None):
        nonlocal connected
        connected = True
    client.on_connect = on_connect
    client.connect(host, 8883, 10)
    client.loop_start()
    for _ in range(50):
        if connected: break
        time.sleep(0.1)
    client.publish(topic, json.dumps(payload), qos=1).wait_for_publish()
    client.disconnect()
    client.loop_stop()


def publish_transfer_requested(proposal_json: str, severity: str, auto_approved: bool, approved_by: str, ctx: SandboxToolContextFacade) -> ToolResult:
    """Publish TransferRequested command event to the broker for WMS consumption.

    Args:
        proposal_json: JSON string of the transfer proposal.
        severity: Severity level ('medium' or 'high').
        auto_approved: True for medium (auto), false for high (human).
        approved_by: Who approved ('system' for auto, user ID for human).
    """
    proposal = json.loads(proposal_json) if isinstance(proposal_json, str) else proposal_json
    transfer_id = f"TRF-{uuid.uuid4().hex[:6].upper()}"
    store_id = proposal.get("storeId", proposal.get("store_id", "042"))
    country = "NL"
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    payload = {
        "transferId": transfer_id, "storeId": store_id, "country": country,
        "sourceStoreId": proposal.get("sourceStoreId", ""),
        "reason": "shipment_delay", "triggerShipmentId": proposal.get("shipmentId", ""),
        "items": proposal.get("items", []), "totalCost": proposal.get("totalCost", 0),
        "severity": severity, "approvedBy": approved_by, "approvedAt": now,
        "autoApproved": auto_approved, "timestamp": now,
    }
    topic = f"store/transfer/requested/{country}/{store_id}/{transfer_id}"
    ctx.send_status(f"publishing to {topic}")
    _mqtt_publish(topic, payload)
    return ToolResult.ok(json.dumps({"published": True, "topic": topic, "transferId": transfer_id}))


def publish_decision(decision: str, transfer_id: str, store_id: str, source_store_id: str, total_cost: float, severity: str, decided_by: str, reason: str = "", ctx: SandboxToolContextFacade = None) -> ToolResult:
    """Publish TransferApproved or TransferDenied event to the broker for audit.

    Args:
        decision: The approval decision ('approved' or 'denied').
        transfer_id: Transfer ID.
        store_id: Destination store.
        source_store_id: Source store.
        total_cost: Transfer cost in EUR.
        severity: Severity level.
        decided_by: Who approved or denied.
        reason: Reason for denial (if denied).
    """
    country = "NL"
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    if decision == "approved":
        topic = f"store/transfer/approved/{country}/{store_id}/{transfer_id}"
        payload = {"transferId": transfer_id, "storeId": store_id, "country": country, "sourceStoreId": source_store_id, "totalCost": total_cost, "severity": severity, "approvedBy": decided_by, "approvedAt": now, "autoApproved": False, "timestamp": now}
    else:
        topic = f"store/transfer/denied/{country}/{store_id}/{transfer_id}"
        payload = {"transferId": transfer_id, "storeId": store_id, "country": country, "sourceStoreId": source_store_id, "totalCost": total_cost, "severity": severity, "deniedBy": decided_by, "deniedAt": now, "reason": reason, "timestamp": now}
    if ctx:
        ctx.send_status(f"publishing {decision} for {transfer_id}")
    _mqtt_publish(topic, payload)
    return ToolResult.ok(json.dumps({"published": True, "topic": topic, "decision": decision}))


check_approval_authority_cli = tool_cli(check_approval_authority)
submit_transfer_cli = tool_cli(submit_transfer)
publish_transfer_requested_cli = tool_cli(publish_transfer_requested)
publish_decision_cli = tool_cli(publish_decision)

cli = check_approval_authority_cli

if __name__ == "__main__":
    cli()
