#!/usr/bin/env python3
"""Seed the SQLite database with demo data for FreshCo Stock-out Firefighter.

Seed data is rigged for the demo scenario:
- Store 042 (Amsterdam Oost): truck delayed 3 hours, milk and bread will stock out
- Store 017 (Amsterdam West): surplus stock, nearest transfer source
- Store 089 (Utrecht Centrum): backup store

Run: python3 data/seed.py
Output: data/freshco.db
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "freshco.db")


def create_tables(cur):
    cur.executescript("""
        DROP TABLE IF EXISTS stores;
        DROP TABLE IF EXISTS inventory;
        DROP TABLE IF EXISTS sales_rates;

        CREATE TABLE stores (
            store_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            lat REAL NOT NULL,
            lon REAL NOT NULL
        );

        -- Transfer times between stores (minutes)
        DROP TABLE IF EXISTS transfer_times;
        CREATE TABLE transfer_times (
            from_store_id TEXT NOT NULL,
            to_store_id TEXT NOT NULL,
            transfer_time_min INTEGER NOT NULL,
            PRIMARY KEY (from_store_id, to_store_id)
        );

        CREATE TABLE inventory (
            store_id TEXT NOT NULL,
            sku TEXT NOT NULL,
            product_name TEXT NOT NULL,
            category TEXT NOT NULL CHECK (category IN ('perishable', 'non_perishable', 'frozen')),
            current_stock INTEGER NOT NULL,
            reorder_point INTEGER NOT NULL,
            unit_cost REAL NOT NULL,
            PRIMARY KEY (store_id, sku)
        );

        CREATE TABLE sales_rates (
            store_id TEXT NOT NULL,
            sku TEXT NOT NULL,
            hour INTEGER NOT NULL CHECK (hour >= 0 AND hour <= 23),
            avg_units_sold REAL NOT NULL,
            PRIMARY KEY (store_id, sku, hour)
        );
    """)


def seed_stores(cur):
    stores = [
        ("042", "Amsterdam Oost", 52.361, 4.928),
        ("017", "Amsterdam West", 52.375, 4.862),
        ("089", "Utrecht Centrum", 52.091, 5.121),
    ]
    cur.executemany("INSERT INTO stores VALUES (?, ?, ?, ?)", stores)

    # Transfer times (symmetric)
    times = [
        ("042", "017", 25), ("017", "042", 25),
        ("042", "089", 45), ("089", "042", 45),
        ("017", "089", 50), ("089", "017", 50),
    ]
    cur.executemany("INSERT INTO transfer_times VALUES (?, ?, ?)", times)


def seed_inventory(cur):
    """Seed inventory for all 3 stores.

    Store 042 is rigged so milk and bread stock out in a 3-hour delay:
    - Milk: 24 units, sells ~8.5/hr → 24 - (8.5 × 3) = -1.5 → STOCK OUT
    - Bread: 18 units, sells ~6/hr → 18 - (6 × 3) = 0 → STOCK OUT
    - Beer: 30 units, sells ~2/hr → 30 - (2 × 3) = 24 → safe
    - Soap: 45 units, sells ~1/hr → 45 - (1 × 3) = 42 → safe

    Store 017 has surplus for milk and bread (transfer source).
    Store 089 has moderate stock (backup).
    """
    # (store_id, sku, product_name, category, current_stock, reorder_point, unit_cost)
    products = [
        # === Perishable ===
        ("NL-MILK-001", "Whole Milk 1L", "perishable", 0.89),
        ("NL-MILK-002", "Semi-Skimmed Milk 1L", "perishable", 0.85),
        ("NL-BREAD-001", "White Bread 800g", "perishable", 1.15),
        ("NL-BREAD-002", "Whole Wheat Bread 800g", "perishable", 1.20),
        ("NL-EGGS-001", "Free Range Eggs 10pk", "perishable", 2.49),
        ("NL-YOGURT-001", "Natural Yogurt 500g", "perishable", 1.35),
        ("NL-CHEESE-001", "Gouda Young 500g", "perishable", 3.49),
        ("NL-CHEESE-002", "Gouda Aged 300g", "perishable", 4.29),
        ("NL-BUTTER-001", "Butter Unsalted 250g", "perishable", 1.89),
        ("NL-JUICE-001", "Fresh Orange Juice 1L", "perishable", 2.19),
        # === Non-perishable ===
        ("NL-BEER-010", "Heineken 6-pack", "non_perishable", 5.49),
        ("NL-BEER-011", "Amstel Radler 6-pack", "non_perishable", 4.99),
        ("NL-SOAP-005", "Hand Soap 500ml", "non_perishable", 2.29),
        ("NL-PASTA-001", "Spaghetti 500g", "non_perishable", 1.09),
        ("NL-RICE-001", "Basmati Rice 1kg", "non_perishable", 2.49),
        ("NL-COFFEE-001", "Filter Coffee 500g", "non_perishable", 4.99),
        ("NL-TEA-001", "English Breakfast 20pk", "non_perishable", 1.89),
        ("NL-CEREAL-001", "Oats 500g", "non_perishable", 1.59),
        ("NL-OIL-001", "Olive Oil 500ml", "non_perishable", 3.99),
        ("NL-SUGAR-001", "White Sugar 1kg", "non_perishable", 1.19),
        # === Frozen ===
        ("NL-FRIES-001", "Frozen Fries 1kg", "frozen", 1.79),
        ("NL-PIZZA-001", "Frozen Pizza Margherita", "frozen", 2.99),
        ("NL-ICECREAM-001", "Vanilla Ice Cream 500ml", "frozen", 3.49),
        ("NL-FISH-001", "Frozen Fish Fillets 400g", "frozen", 4.49),
        ("NL-VEGS-001", "Frozen Peas 450g", "frozen", 1.29),
        ("NL-VEGS-002", "Frozen Spinach 450g", "frozen", 1.39),
        ("NL-CHICKEN-001", "Frozen Chicken Breast 500g", "frozen", 4.99),
        ("NL-BITTERBALLEN-001", "Bitterballen 20pk", "frozen", 3.29),
        ("NL-KROKET-001", "Kroketten 10pk", "frozen", 2.89),
        ("NL-STAMPPOT-001", "Stamppot Mix 600g", "frozen", 2.59),
    ]

    # Store 042: low stock on perishables (demo scenario — truck delayed)
    stock_042 = {
        "NL-MILK-001": 24, "NL-MILK-002": 20,
        "NL-BREAD-001": 15, "NL-BREAD-002": 18,
        "NL-EGGS-001": 12, "NL-YOGURT-001": 14,
        "NL-CHEESE-001": 8, "NL-CHEESE-002": 6,
        "NL-BUTTER-001": 10, "NL-JUICE-001": 16,
        "NL-BEER-010": 30, "NL-BEER-011": 25,
        "NL-SOAP-005": 45, "NL-PASTA-001": 35,
        "NL-RICE-001": 20, "NL-COFFEE-001": 18,
        "NL-TEA-001": 22, "NL-CEREAL-001": 15,
        "NL-OIL-001": 12, "NL-SUGAR-001": 28,
        "NL-FRIES-001": 20, "NL-PIZZA-001": 15,
        "NL-ICECREAM-001": 10, "NL-FISH-001": 8,
        "NL-VEGS-001": 18, "NL-VEGS-002": 14,
        "NL-CHICKEN-001": 12, "NL-BITTERBALLEN-001": 20,
        "NL-KROKET-001": 16, "NL-STAMPPOT-001": 10,
    }

    # Store 017: surplus on perishables (transfer source)
    stock_017 = {
        "NL-MILK-001": 80, "NL-MILK-002": 65,
        "NL-BREAD-001": 55, "NL-BREAD-002": 60,
        "NL-EGGS-001": 40, "NL-YOGURT-001": 35,
        "NL-CHEESE-001": 25, "NL-CHEESE-002": 18,
        "NL-BUTTER-001": 30, "NL-JUICE-001": 40,
        "NL-BEER-010": 50, "NL-BEER-011": 40,
        "NL-SOAP-005": 60, "NL-PASTA-001": 45,
        "NL-RICE-001": 30, "NL-COFFEE-001": 25,
        "NL-TEA-001": 30, "NL-CEREAL-001": 20,
        "NL-OIL-001": 18, "NL-SUGAR-001": 35,
        "NL-FRIES-001": 30, "NL-PIZZA-001": 25,
        "NL-ICECREAM-001": 20, "NL-FISH-001": 15,
        "NL-VEGS-001": 25, "NL-VEGS-002": 20,
        "NL-CHICKEN-001": 18, "NL-BITTERBALLEN-001": 30,
        "NL-KROKET-001": 22, "NL-STAMPPOT-001": 15,
    }

    # Store 089: moderate stock (backup)
    stock_089 = {
        "NL-MILK-001": 40, "NL-MILK-002": 35,
        "NL-BREAD-001": 30, "NL-BREAD-002": 28,
        "NL-EGGS-001": 20, "NL-YOGURT-001": 18,
        "NL-CHEESE-001": 15, "NL-CHEESE-002": 10,
        "NL-BUTTER-001": 16, "NL-JUICE-001": 22,
        "NL-BEER-010": 35, "NL-BEER-011": 30,
        "NL-SOAP-005": 50, "NL-PASTA-001": 40,
        "NL-RICE-001": 25, "NL-COFFEE-001": 20,
        "NL-TEA-001": 25, "NL-CEREAL-001": 18,
        "NL-OIL-001": 15, "NL-SUGAR-001": 30,
        "NL-FRIES-001": 25, "NL-PIZZA-001": 20,
        "NL-ICECREAM-001": 15, "NL-FISH-001": 12,
        "NL-VEGS-001": 22, "NL-VEGS-002": 18,
        "NL-CHICKEN-001": 15, "NL-BITTERBALLEN-001": 25,
        "NL-KROKET-001": 18, "NL-STAMPPOT-001": 12,
    }

    reorder_points = {
        "perishable": 10,
        "non_perishable": 8,
        "frozen": 6,
    }

    for sku, name, category, unit_cost in products:
        rp = reorder_points[category]
        for store_id, stock_map in [("042", stock_042), ("017", stock_017), ("089", stock_089)]:
            cur.execute(
                "INSERT INTO inventory VALUES (?, ?, ?, ?, ?, ?, ?)",
                (store_id, sku, name, category, stock_map[sku], rp, unit_cost),
            )


def seed_sales_rates(cur):
    """Seed hourly sales rates for peak hours (08:00–20:00).

    Store 042 rates are set so milk and bread stock out in 3 hours:
    - Milk: ~8.5 units/hour during peak
    - Bread: ~6 units/hour during peak
    - Beer: ~2 units/hour
    - Soap: ~1 unit/hour
    """
    # Base rates per SKU for store 042 (units per hour during peak)
    base_rates_042 = {
        "NL-MILK-001": 8.5, "NL-MILK-002": 6.0,
        "NL-BREAD-001": 5.5, "NL-BREAD-002": 6.0,
        "NL-EGGS-001": 3.0, "NL-YOGURT-001": 3.5,
        "NL-CHEESE-001": 2.0, "NL-CHEESE-002": 1.5,
        "NL-BUTTER-001": 2.5, "NL-JUICE-001": 4.0,
        "NL-BEER-010": 2.0, "NL-BEER-011": 1.5,
        "NL-SOAP-005": 1.0, "NL-PASTA-001": 1.5,
        "NL-RICE-001": 1.0, "NL-COFFEE-001": 2.0,
        "NL-TEA-001": 1.5, "NL-CEREAL-001": 1.0,
        "NL-OIL-001": 0.5, "NL-SUGAR-001": 1.0,
        "NL-FRIES-001": 1.5, "NL-PIZZA-001": 1.0,
        "NL-ICECREAM-001": 1.5, "NL-FISH-001": 0.8,
        "NL-VEGS-001": 1.2, "NL-VEGS-002": 0.8,
        "NL-CHICKEN-001": 1.0, "NL-BITTERBALLEN-001": 1.5,
        "NL-KROKET-001": 1.2, "NL-STAMPPOT-001": 0.6,
    }

    # Hour multipliers (peak pattern: ramps up morning, peaks midday, trails off evening)
    hour_multipliers = {
        8: 0.6, 9: 0.8, 10: 1.0, 11: 1.1, 12: 1.3,
        13: 1.2, 14: 1.0, 15: 0.9, 16: 1.0, 17: 1.2,
        18: 1.1, 19: 0.8, 20: 0.5,
    }

    # Store multipliers (017 is busier, 089 is quieter)
    store_multipliers = {"042": 1.0, "017": 1.2, "089": 0.8}

    for store_id, store_mult in store_multipliers.items():
        for sku, base_rate in base_rates_042.items():
            for hour, hour_mult in hour_multipliers.items():
                rate = round(base_rate * hour_mult * store_mult, 1)
                cur.execute(
                    "INSERT INTO sales_rates VALUES (?, ?, ?, ?)",
                    (store_id, sku, hour, rate),
                )


def verify(cur):
    """Verify the demo scenario works."""
    print("\n=== Verification ===")

    # Store 042 inventory
    cur.execute("SELECT COUNT(*) FROM inventory WHERE store_id = '042'")
    print(f"Store 042 SKUs: {cur.fetchone()[0]}")

    # Demo scenario: 3-hour delay, SKUs on truck
    skus_on_truck = ["NL-MILK-001", "NL-BREAD-002", "NL-BEER-010", "NL-SOAP-005"]
    print(f"\nDemo scenario: truck to store 042 delayed 3 hours")
    print(f"SKUs on truck: {skus_on_truck}")
    print(f"{'SKU':<20} {'Stock':>6} {'Sales/3hr':>10} {'Projected':>10} {'Reorder':>8} {'At risk?':>9}")
    print("-" * 70)

    for sku in skus_on_truck:
        cur.execute("SELECT current_stock, reorder_point FROM inventory WHERE store_id='042' AND sku=?", (sku,))
        stock, rp = cur.fetchone()
        cur.execute("""
            SELECT SUM(avg_units_sold) FROM sales_rates
            WHERE store_id='042' AND sku=? AND hour BETWEEN 12 AND 14
        """, (sku,))
        sales_3hr = round(cur.fetchone()[0] or 0, 1)
        projected = round(stock - sales_3hr, 1)
        at_risk = "YES" if projected <= rp else "no"
        print(f"{sku:<20} {stock:>6} {sales_3hr:>10.1f} {projected:>10.1f} {rp:>8} {at_risk:>9}")

    # Store 017 surplus check
    print(f"\nStore 017 surplus for transfer:")
    for sku in ["NL-MILK-001", "NL-BREAD-002"]:
        cur.execute("SELECT current_stock, reorder_point FROM inventory WHERE store_id='017' AND sku=?", (sku,))
        stock, rp = cur.fetchone()
        surplus = stock - rp
        print(f"  {sku}: stock={stock}, reorder={rp}, surplus={surplus}")


def main():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    create_tables(cur)
    seed_stores(cur)
    seed_inventory(cur)
    seed_sales_rates(cur)

    conn.commit()
    verify(cur)
    conn.close()

    print(f"\nDatabase created: {DB_PATH}")


if __name__ == "__main__":
    main()
