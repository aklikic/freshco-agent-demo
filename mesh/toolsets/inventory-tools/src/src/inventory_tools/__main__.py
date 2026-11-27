"""FreshCo inventory tools — stubbed with demo data.

Tools return pre-computed data matching the demo scenario.
No external DB needed — runs cleanly in the STR sandbox.
"""

import json
from sam_tool_sdk import SandboxToolContextFacade, ToolResult, tool_cli

# === Demo data (from data/seed.py) ===

INVENTORY = {
    "042": {
        "NL-MILK-001": {"product_name": "Whole Milk 1L", "category": "perishable", "current_stock": 24, "reorder_point": 10, "unit_cost": 0.89},
        "NL-MILK-002": {"product_name": "Semi-Skimmed Milk 1L", "category": "perishable", "current_stock": 20, "reorder_point": 10, "unit_cost": 0.85},
        "NL-BREAD-001": {"product_name": "White Bread 800g", "category": "perishable", "current_stock": 15, "reorder_point": 10, "unit_cost": 1.15},
        "NL-BREAD-002": {"product_name": "Whole Wheat Bread 800g", "category": "perishable", "current_stock": 18, "reorder_point": 10, "unit_cost": 1.20},
        "NL-BEER-010": {"product_name": "Heineken 6-pack", "category": "non_perishable", "current_stock": 30, "reorder_point": 8, "unit_cost": 5.49},
        "NL-SOAP-005": {"product_name": "Hand Soap 500ml", "category": "non_perishable", "current_stock": 45, "reorder_point": 8, "unit_cost": 2.29},
        "NL-EGGS-001": {"product_name": "Free Range Eggs 10pk", "category": "perishable", "current_stock": 12, "reorder_point": 10, "unit_cost": 2.49},
        "NL-YOGURT-001": {"product_name": "Natural Yogurt 500g", "category": "perishable", "current_stock": 14, "reorder_point": 10, "unit_cost": 1.35},
        "NL-CHEESE-001": {"product_name": "Gouda Young 500g", "category": "perishable", "current_stock": 8, "reorder_point": 10, "unit_cost": 3.49},
        "NL-JUICE-001": {"product_name": "Fresh Orange Juice 1L", "category": "perishable", "current_stock": 16, "reorder_point": 10, "unit_cost": 2.19},
    },
    "017": {
        "NL-MILK-001": {"product_name": "Whole Milk 1L", "category": "perishable", "current_stock": 80, "reorder_point": 10, "unit_cost": 0.89},
        "NL-MILK-002": {"product_name": "Semi-Skimmed Milk 1L", "category": "perishable", "current_stock": 65, "reorder_point": 10, "unit_cost": 0.85},
        "NL-BREAD-001": {"product_name": "White Bread 800g", "category": "perishable", "current_stock": 55, "reorder_point": 10, "unit_cost": 1.15},
        "NL-BREAD-002": {"product_name": "Whole Wheat Bread 800g", "category": "perishable", "current_stock": 60, "reorder_point": 10, "unit_cost": 1.20},
        "NL-EGGS-001": {"product_name": "Free Range Eggs 10pk", "category": "perishable", "current_stock": 40, "reorder_point": 10, "unit_cost": 2.49},
        "NL-YOGURT-001": {"product_name": "Natural Yogurt 500g", "category": "perishable", "current_stock": 35, "reorder_point": 10, "unit_cost": 1.35},
        "NL-BEER-010": {"product_name": "Heineken 6-pack", "category": "non_perishable", "current_stock": 50, "reorder_point": 8, "unit_cost": 5.49},
        "NL-SOAP-005": {"product_name": "Hand Soap 500ml", "category": "non_perishable", "current_stock": 60, "reorder_point": 8, "unit_cost": 2.29},
    },
    "089": {
        "NL-MILK-001": {"product_name": "Whole Milk 1L", "category": "perishable", "current_stock": 40, "reorder_point": 10, "unit_cost": 0.89},
        "NL-BREAD-002": {"product_name": "Whole Wheat Bread 800g", "category": "perishable", "current_stock": 28, "reorder_point": 10, "unit_cost": 1.20},
    },
}

# Hourly sales rates for store 042 (peak hours, units/hour)
# Hourly sales rates for store 042 (peak hours, units/hour)
# All SKUs that appear in test cases must have rates
SALES_RATES_042 = {
    "NL-MILK-001": {8: 5.1, 9: 6.8, 10: 8.5, 11: 9.4, 12: 11.1, 13: 10.2, 14: 8.5, 15: 7.7, 16: 8.5, 17: 10.2, 18: 9.4, 19: 6.8, 20: 4.3},
    "NL-MILK-002": {8: 4.2, 9: 5.6, 10: 7.0, 11: 7.7, 12: 9.1, 13: 8.4, 14: 7.0, 15: 6.3, 16: 7.0, 17: 8.4, 18: 7.7, 19: 5.6, 20: 3.5},
    "NL-BREAD-001": {8: 3.3, 9: 4.4, 10: 5.5, 11: 6.1, 12: 7.2, 13: 6.6, 14: 5.5, 15: 5.0, 16: 5.5, 17: 6.6, 18: 6.1, 19: 4.4, 20: 2.8},
    "NL-BREAD-002": {8: 3.6, 9: 4.8, 10: 6.0, 11: 6.6, 12: 7.8, 13: 7.2, 14: 6.0, 15: 5.4, 16: 6.0, 17: 7.2, 18: 6.6, 19: 4.8, 20: 3.0},
    "NL-EGGS-001": {8: 1.8, 9: 2.4, 10: 3.0, 11: 3.3, 12: 3.9, 13: 3.6, 14: 3.0, 15: 2.7, 16: 3.0, 17: 3.6, 18: 3.3, 19: 2.4, 20: 1.5},
    "NL-YOGURT-001": {8: 2.1, 9: 2.8, 10: 3.5, 11: 3.9, 12: 4.6, 13: 4.2, 14: 3.5, 15: 3.2, 16: 3.5, 17: 4.2, 18: 3.9, 19: 2.8, 20: 1.8},
    "NL-BEER-010": {8: 1.2, 9: 1.6, 10: 2.0, 11: 2.2, 12: 2.6, 13: 2.4, 14: 2.0, 15: 1.8, 16: 2.0, 17: 2.4, 18: 2.2, 19: 1.6, 20: 1.0},
    "NL-SOAP-005": {8: 0.6, 9: 0.8, 10: 1.0, 11: 1.1, 12: 1.3, 13: 1.2, 14: 1.0, 15: 0.9, 16: 1.0, 17: 1.2, 18: 1.1, 19: 0.8, 20: 0.5},
}

STORES = {
    "042": {"name": "Amsterdam Oost", "lat": 52.361, "lon": 4.928},
    "017": {"name": "Amsterdam West", "lat": 52.375, "lon": 4.862},
    "089": {"name": "Utrecht Centrum", "lat": 52.091, "lon": 5.121},
}

TRANSFER_TIMES = {
    "042": [("017", 25), ("089", 45)],
    "017": [("042", 25), ("089", 50)],
    "089": [("042", 45), ("017", 50)],
}


def query_inventory(store_id: str, skus: list[str], ctx: SandboxToolContextFacade) -> ToolResult:
    """Query current stock levels for specific SKUs at a given store.

    Args:
        store_id: The store ID to query (e.g. '042').
        skus: List of SKU codes to look up (e.g. ['NL-MILK-001', 'NL-BREAD-002']).
    """
    ctx.send_status(f"querying inventory for store {store_id}")
    store_inv = INVENTORY.get(store_id, {})
    items = []
    for sku in skus:
        if sku in store_inv:
            item = {"store_id": store_id, "sku": sku, **store_inv[sku]}
            items.append(item)
    return ToolResult.ok(json.dumps({"store_id": store_id, "items": items, "count": len(items)}))


def query_sales_rates(store_id: str, skus: list[str], hour_start: str, hour_end: str, ctx: SandboxToolContextFacade) -> ToolResult:
    """Query average hourly sales rates for SKUs at a store within a time window.

    Pass hours as integers 0-23 (e.g. 12, 15) or as ISO timestamps.

    Args:
        store_id: The store ID to query (e.g. '042').
        skus: List of SKU codes to look up.
        hour_start: Start hour as integer 0-23 or ISO timestamp.
        hour_end: End hour as integer 0-23 or ISO timestamp.
    """
    def parse_hour(v):
        if isinstance(v, (int, float)):
            return int(v)
        s = str(v)
        if "T" in s:
            try: return int(s.split("T")[1].split(":")[0])
            except: pass
        try: return int(s)
        except: return 12

    h_start = parse_hour(hour_start)
    h_end = parse_hour(hour_end)
    ctx.send_status(f"querying sales rates for store {store_id}, hours {h_start}-{h_end}")

    rates = SALES_RATES_042 if store_id == "042" else {}
    result_rates = []
    totals = {}
    for sku in skus:
        sku_rates = rates.get(sku, {})
        total = 0
        for h in range(h_start, h_end + 1):
            rate = sku_rates.get(h, 0)
            result_rates.append({"store_id": store_id, "sku": sku, "hour": h, "avg_units_sold": rate})
            total += rate
        totals[sku] = round(total, 1)

    return ToolResult.ok(json.dumps({
        "store_id": store_id, "hour_range": f"{h_start}-{h_end}",
        "rates": result_rates, "totals_by_sku": totals,
    }))


def lookup_store_directory(from_store_id: str, ctx: SandboxToolContextFacade) -> ToolResult:
    """Get nearby stores sorted by transfer time from a given store.

    Args:
        from_store_id: The store to find nearby stores for (e.g. '042').
    """
    ctx.send_status(f"looking up stores near {from_store_id}")
    nearby = []
    for to_id, time_min in TRANSFER_TIMES.get(from_store_id, []):
        s = STORES.get(to_id, {})
        nearby.append({"store_id": to_id, "name": s.get("name", ""), "lat": s.get("lat", 0), "lon": s.get("lon", 0), "transfer_time_min": time_min})
    return ToolResult.ok(json.dumps({"from_store_id": from_store_id, "nearby_stores": nearby}))


def query_store_inventory(store_id: str, skus: list[str], ctx: SandboxToolContextFacade) -> ToolResult:
    """Check stock at a candidate source store for specific SKUs including surplus.

    Args:
        store_id: The candidate source store ID (e.g. '017').
        skus: List of SKU codes to check.
    """
    ctx.send_status(f"checking surplus at store {store_id}")
    store_inv = INVENTORY.get(store_id, {})
    items = []
    for sku in skus:
        if sku in store_inv:
            d = store_inv[sku]
            items.append({"store_id": store_id, "sku": sku, **d, "available_surplus": d["current_stock"] - d["reorder_point"]})
    return ToolResult.ok(json.dumps({"store_id": store_id, "items": items}))


query_inventory_cli = tool_cli(query_inventory)
query_sales_rates_cli = tool_cli(query_sales_rates)
lookup_store_directory_cli = tool_cli(lookup_store_directory)
query_store_inventory_cli = tool_cli(query_store_inventory)
cli = query_inventory_cli

if __name__ == "__main__":
    cli()
