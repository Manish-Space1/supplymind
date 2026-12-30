import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
n = 50
skus = [f"SKU-{i:03d}" for i in range(1, n + 1)]
parts = ["Bearing", "V-Belt", "Hex Bolt", "Spur Gear", "Oil Seal"]
suppliers = ["SKF India", "Timken", "NBC Bearings", "Fenner", "Unbrako"]

inventory = pd.DataFrame({
    "sku": skus,
    "item_name": [f"{rng.choice(parts)} {i}" for i in range(1, n + 1)],
    "supplier": rng.choice(suppliers, n),
    "unit_cost": rng.integers(50, 5000, n),
    "on_hand": rng.integers(0, 600, n),
    "lead_time_days": rng.integers(3, 30, n),
})

dates = pd.date_range(end="2026-12-28", periods=90)
avg_demand = rng.integers(2, 30, n)
sales = pd.DataFrame(
    [(d.date(), sku, rng.poisson(avg)) for sku, avg in zip(skus, avg_demand) for d in dates],
    columns=["date", "sku", "units_sold"],
)

inventory.to_csv("data/inventory.csv", index=False)
sales.to_csv("data/sales.csv", index=False)
print(inventory.head())
print(sales.head())
print("Inventory rows:", len(inventory), "| Sales rows:", len(sales))