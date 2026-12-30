import pandas as pd
from langchain_core.tools import tool

inventory = pd.read_csv("data/inventory.csv")
sales = pd.read_csv("data/sales.csv")


def avg_daily_demand(sku: str, days: int = 30) -> float:
    """Average units sold per day over the last `days` days."""
    recent = sales[sales["sku"] == sku].tail(days)
    return recent["units_sold"].mean()


@tool
def days_until_stockout(sku: str) -> dict:
    """Check how many days of stock are left for a SKU (e.g. 'SKU-005') and whether
    it will run out before a new order from the supplier could arrive."""
    row = inventory[inventory["sku"] == sku]
    if row.empty:
        return {"error": f"{sku} not found"}
    row = row.iloc[0]
    demand = avg_daily_demand(sku)
    days_left = round(float(row["on_hand"]) / demand, 1) if demand > 0 else None
    lead = int(row["lead_time_days"])
    if days_left is None:
        status = "no recent demand"
    elif days_left < lead:
        status = "CRITICAL: will run out before a new order arrives"
    elif days_left < lead + 7:
        status = "ORDER NOW: within a week of the lead time"
    else:
        status = "OK"
    return {"sku": sku, "item": row["item_name"], "on_hand": int(row["on_hand"]),
            "avg_daily_demand": round(float(demand), 1), "days_left": days_left,
            "lead_time_days": lead, "status": status}
import math
import pandas as pd
from langchain_core.tools import tool

inventory = pd.read_csv("data/inventory.csv")
sales = pd.read_csv("data/sales.csv")

ORDER_COST = 500          # rupees spent per purchase order (paperwork, transport)
HOLDING_RATE = 0.20       # yearly cost of storing stock = 20% of its value
Z_95 = 1.65               # service-level factor for 95% (no stock-out in 95% of cycles)


def get_item(sku: str):
    row = inventory[inventory["sku"] == sku]
    return None if row.empty else row.iloc[0]


def demand_stats(sku: str, days: int = 30):
    recent = sales[sales["sku"] == sku].tail(days)["units_sold"]
    return float(recent.mean()), float(recent.std())


@tool
def days_until_stockout(sku: str) -> dict:
    """Check how many days of stock are left for a SKU (e.g. 'SKU-005') and whether
    it will run out before a new order from the supplier could arrive."""
    item = get_item(sku)
    if item is None:
        return {"error": f"{sku} not found"}
    avg, _ = demand_stats(sku)
    days_left = round(int(item["on_hand"]) / avg, 1) if avg > 0 else None
    lead = int(item["lead_time_days"])
    if days_left is None:
        status = "no recent demand"
    elif days_left < lead:
        status = "CRITICAL: will run out before a new order arrives"
    elif days_left < lead + 7:
        status = "ORDER NOW: within a week of the lead time"
    else:
        status = "OK"
    return {"sku": sku, "item": item["item_name"], "on_hand": int(item["on_hand"]),
            "avg_daily_demand": round(avg, 1), "days_left": days_left,
            "lead_time_days": lead, "status": status}


@tool
def reorder_point(sku: str) -> dict:
    """Calculate the safety stock and reorder point for a SKU: the stock level at which
    a new order must be placed so it arrives before stock runs out (95% service level)."""
    item = get_item(sku)
    if item is None:
        return {"error": f"{sku} not found"}
    avg, std = demand_stats(sku)
    lead = int(item["lead_time_days"])
    safety = Z_95 * std * math.sqrt(lead)
    rop = avg * lead + safety
    on_hand = int(item["on_hand"])
    return {"sku": sku, "avg_daily_demand": round(avg, 1), "lead_time_days": lead,
            "safety_stock": round(safety), "reorder_point": round(rop),
            "on_hand": on_hand, "below_reorder_point": on_hand < rop}


@tool
def economic_order_quantity(sku: str) -> dict:
    """Calculate the EOQ (Economic Order Quantity) for a SKU: the order size that
    minimises total ordering plus storage cost over a year."""
    item = get_item(sku)
    if item is None:
        return {"error": f"{sku} not found"}
    avg, _ = demand_stats(sku)
    annual_demand = avg * 365
    holding_cost = HOLDING_RATE * int(item["unit_cost"])
    eoq = math.sqrt(2 * annual_demand * ORDER_COST / holding_cost)
    return {"sku": sku, "annual_demand": round(annual_demand),
            "unit_cost": int(item["unit_cost"]), "eoq_units": round(eoq),
            "orders_per_year": round(annual_demand / eoq, 1)}

@tool
def recommend_order(sku: str) -> dict:
    """Give the recommended purchase order for one SKU: how many units to order and
    how urgent it is. Use this whenever the user asks what to order or what to do."""
    s = days_until_stockout.invoke({"sku": sku})
    if "error" in s:
        return s
    r = reorder_point.invoke({"sku": sku})
    e = economic_order_quantity.invoke({"sku": sku})
    gap = max(0, r["reorder_point"] - r["on_hand"])
    if s["status"].startswith("CRITICAL"):
        qty = max(e["eoq_units"], gap)
        short = round(s["lead_time_days"] - s["days_left"], 1)
        urgency = f"EXPEDITE: at normal lead time, stock runs out about {short} days before delivery"
    elif r["below_reorder_point"]:
        qty = max(e["eoq_units"], gap)
        urgency = "ORDER TODAY: below reorder point"
    elif s["status"].startswith("ORDER NOW"):
        qty = e["eoq_units"]
        days_to_rop = round((r["on_hand"] - r["reorder_point"]) / s["avg_daily_demand"], 1)
        urgency = f"ORDER SOON: reaches reorder point in {days_to_rop} days"
    else:
        qty, urgency = 0, "No order needed now"
    return {"sku": sku, "item": s["item"], "on_hand": s["on_hand"], "days_left": s["days_left"],
            "lead_time_days": s["lead_time_days"], "reorder_point": r["reorder_point"],
            "eoq_units": e["eoq_units"], "order_qty": qty, "urgency": urgency}


@tool
def stockout_risk_report() -> list:
    """List all SKUs that are CRITICAL or need ordering soon, most urgent first, each with
    its recommended order. Use this for 'which items are at risk' or 'what should I order'."""
    results = [days_until_stockout.invoke({"sku": s}) for s in inventory["sku"]]
    risky = [r for r in results if r.get("status", "").startswith(("CRITICAL", "ORDER NOW"))]
    risky.sort(key=lambda r: r["days_left"] if r["days_left"] is not None else 0)
    return [recommend_order.invoke({"sku": r["sku"]}) for r in risky]