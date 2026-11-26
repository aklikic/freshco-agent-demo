"""SAM tool package — re-exports tool_cli entry points."""

from .__main__ import (
    check_approval_authority_cli,
    submit_transfer_cli,
    publish_transfer_requested_cli,
    publish_decision_cli,
)

cli = check_approval_authority_cli

__all__ = [
    "cli",
    "check_approval_authority_cli",
    "submit_transfer_cli",
    "publish_transfer_requested_cli",
    "publish_decision_cli",
]
