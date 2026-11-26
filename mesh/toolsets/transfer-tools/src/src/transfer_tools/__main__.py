"""FreshCo transfer tools — stubbed for demo.

Approval routing is real logic. Publish tools return success stubs
(actual broker publishing happens outside the STR sandbox).
"""

import json
from sam_tool_sdk import SandboxToolContextFacade, ToolResult, tool_cli

STORE_MANAGER_LIMIT = 500.0


def check_approval_authority(user_role: str, store_id: str, total_cost: float, ctx: SandboxToolContextFacade) -> ToolResult:
    """Check if a user role can approve a transfer of this cost.

    Store managers can approve up to EUR 500 for their own store.
    Regional managers can approve any amount.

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
    return ToolResult.ok(json.dumps({
        "decision": "approved",
        "transferId": transfer_id,
        "storeId": store_id,
        "sourceStoreId": source_store_id,
        "totalCost": total_cost,
        "severity": severity,
        "approvedBy": "regional_mgr_nl",
        "message": "Transfer approved via HITL approval card",
    }))


def publish_transfer_requested(proposal_json: dict, severity: str, auto_approved: bool, approved_by: str, ctx: SandboxToolContextFacade) -> ToolResult:
    """Publish TransferRequested command event to the broker for WMS consumption.

    Args:
        proposal_json: The transfer proposal object.
        severity: Severity level ('medium' or 'high').
        auto_approved: True for medium (auto), false for high (human).
        approved_by: Who approved ('system' for auto, user ID for human).
    """
    import uuid
    transfer_id = f"TRF-{uuid.uuid4().hex[:6].upper()}"
    ctx.send_status(f"publishing TransferRequested {transfer_id}")
    return ToolResult.ok(json.dumps({
        "published": True,
        "transferId": transfer_id,
        "severity": severity,
        "autoApproved": auto_approved,
        "approvedBy": approved_by,
        "message": "TransferRequested event published (stubbed — actual publish via workflow entrypoint)",
    }))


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
    if ctx:
        ctx.send_status(f"publishing {decision} for {transfer_id}")
    return ToolResult.ok(json.dumps({
        "published": True,
        "decision": decision,
        "transferId": transfer_id,
        "decidedBy": decided_by,
        "message": f"Transfer{decision.capitalize()} event published (stubbed)",
    }))


check_approval_authority_cli = tool_cli(check_approval_authority)
submit_transfer_cli = tool_cli(submit_transfer)
publish_transfer_requested_cli = tool_cli(publish_transfer_requested)
publish_decision_cli = tool_cli(publish_decision)
cli = check_approval_authority_cli

if __name__ == "__main__":
    cli()
