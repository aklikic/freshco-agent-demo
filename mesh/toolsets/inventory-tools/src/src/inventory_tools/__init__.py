"""SAM tool package — re-exports tool_cli entry points."""

from .__main__ import (
    query_inventory_cli,
    query_sales_rates_cli,
    lookup_store_directory_cli,
    query_store_inventory_cli,
)

# Default
cli = query_inventory_cli

__all__ = [
    "cli",
    "query_inventory_cli",
    "query_sales_rates_cli",
    "lookup_store_directory_cli",
    "query_store_inventory_cli",
]
