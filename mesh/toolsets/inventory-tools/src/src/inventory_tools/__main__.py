"""FreshCo inventory tools — query stock levels, sales rates, and store directory.

Each function is a separate tool, exposed via tool_cli. Multiple entry points
are declared in pyproject.toml [project.scripts].
"""

import json
import os
import sqlite3

from sam_tool_sdk import SandboxToolContextFacade, ToolResult, tool_cli

DB_PATH = os.environ.get("FRESHCO_DB_PATH", os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "..", "..", "..", "data", "freshco.db"
))


def _get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def query_inventory(store_id: str, skus: list[str], ctx: SandboxToolContextFacade) -> ToolResult:
    """Query current stock levels for specific SKUs at a given store.

    Args:
        store_id: The store ID to query (e.g. '042').
        skus: List of SKU codes to look up (e.g. ['NL-MILK-001', 'NL-BREAD-002']).
    """
    ctx.send_status(f"querying inventory for store {store_id}")
    conn = _get_db()
    cur = conn.cursor()
    placeholders = ",".join("?" for _ in skus)
    cur.execute(
        f"""SELECT store_id, sku, product_name, category, current_stock, reorder_point, unit_cost
            FROM inventory WHERE store_id = ? AND sku IN ({placeholders})""",
        [store_id] + skus,
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return ToolResult.ok(json.dumps({"store_id": store_id, "items": rows, "count": len(rows)}))


def query_sales_rates(store_id: str, skus: list[str], hour_start: int, hour_end: int, ctx: SandboxToolContextFacade) -> ToolResult:
    """Query average hourly sales rates for SKUs at a store within a time window.

    Args:
        store_id: The store ID to query (e.g. '042').
        skus: List of SKU codes to look up.
        hour_start: Start hour inclusive (0-23).
        hour_end: End hour inclusive (0-23).
    """
    ctx.send_status(f"querying sales rates for store {store_id}")
    conn = _get_db()
    cur = conn.cursor()
    placeholders = ",".join("?" for _ in skus)
    cur.execute(
        f"""SELECT store_id, sku, hour, avg_units_sold FROM sales_rates
            WHERE store_id = ? AND sku IN ({placeholders}) AND hour >= ? AND hour <= ?
            ORDER BY sku, hour""",
        [store_id] + skus + [hour_start, hour_end],
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    totals = {}
    for row in rows:
        totals[row["sku"]] = totals.get(row["sku"], 0) + row["avg_units_sold"]
    return ToolResult.ok(json.dumps({
        "store_id": store_id, "hour_range": f"{hour_start}-{hour_end}",
        "rates": rows, "totals_by_sku": {k: round(v, 1) for k, v in totals.items()},
    }))


def lookup_store_directory(from_store_id: str, ctx: SandboxToolContextFacade) -> ToolResult:
    """Get nearby stores sorted by transfer time from a given store.

    Args:
        from_store_id: The store to find nearby stores for (e.g. '042').
    """
    ctx.send_status(f"looking up stores near {from_store_id}")
    conn = _get_db()
    cur = conn.cursor()
    cur.execute(
        """SELECT s.store_id, s.name, s.lat, s.lon, t.transfer_time_min
           FROM stores s JOIN transfer_times t ON s.store_id = t.to_store_id
           WHERE t.from_store_id = ? ORDER BY t.transfer_time_min ASC""",
        [from_store_id],
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return ToolResult.ok(json.dumps({"from_store_id": from_store_id, "nearby_stores": rows}))


def query_store_inventory(store_id: str, skus: list[str], ctx: SandboxToolContextFacade) -> ToolResult:
    """Check stock at a candidate source store for specific SKUs including surplus.

    Args:
        store_id: The candidate source store ID (e.g. '017').
        skus: List of SKU codes to check.
    """
    ctx.send_status(f"checking surplus at store {store_id}")
    conn = _get_db()
    cur = conn.cursor()
    placeholders = ",".join("?" for _ in skus)
    cur.execute(
        f"""SELECT store_id, sku, product_name, category, current_stock, reorder_point, unit_cost,
                   (current_stock - reorder_point) AS available_surplus
            FROM inventory WHERE store_id = ? AND sku IN ({placeholders})""",
        [store_id] + skus,
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return ToolResult.ok(json.dumps({"store_id": store_id, "items": rows}))


# Individual CLIs for each tool — referenced by pyproject.toml [project.scripts]
query_inventory_cli = tool_cli(query_inventory)
query_sales_rates_cli = tool_cli(query_sales_rates)
lookup_store_directory_cli = tool_cli(lookup_store_directory)
query_store_inventory_cli = tool_cli(query_store_inventory)

# Default entry point
cli = query_inventory_cli

if __name__ == "__main__":
    cli()
