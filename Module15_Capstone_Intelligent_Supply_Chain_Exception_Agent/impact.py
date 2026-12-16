"""Deterministic supply-chain calculations. The agent calls these through tools; the LLM never does the arithmetic.

  python impact.py            # table: shortage and options for every open exception (planner's view)
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

H = Path(__file__).parent
APPROVAL_LIMIT_EUR = 5000
SERVICE_PENALTY = 0.05            # € penalty per € of value shipped late/partial (contract average)


def db():
    con = sqlite3.connect(H / "data" / "supply.db")
    con.row_factory = sqlite3.Row
    return con


def po_context(po_id: str) -> dict:
    with db() as c:
        po = c.execute("SELECT * FROM purchase_orders WHERE po_id=?", (po_id,)).fetchone()
        if not po:
            return {"error": f"{po_id} not found"}
        so = c.execute("SELECT s.*, cu.tier FROM sales_orders s JOIN customers cu USING(customer) WHERE so_id=?", (po["so_id"],)).fetchone()
        inv = c.execute("SELECT * FROM inventory WHERE sku=? AND site=?", (po["sku"], po["site"])).fetchone()
        sku = c.execute("SELECT * FROM skus WHERE sku=?", (po["sku"],)).fetchone()
    available = max(0, inv["on_hand"] - inv["safety_stock"])
    short = max(0, so["qty"] - available)
    return {"po": dict(po), "sales_order": dict(so), "site_available": available, "units_short": short,
            "value_at_risk_eur": short * sku["unit_price"], "unit_price": sku["unit_price"]}


def options(po_id: str) -> dict:
    ctx = po_context(po_id)
    if "error" in ctx:
        return ctx
    po, so, short = ctx["po"], ctx["sales_order"], ctx["units_short"]
    due = so["due_in_days"]
    opts = []
    if short == 0:
        return {**ctx, "options": [{"option": "monitor", "lead_days": 0, "cost_eur": 0, "feasible": True, "covers_shortage": True,
                                    "approval_required": False, "note": "enough stock above safety stock; no action needed"}]}
    with db() as c:
        for row in c.execute("SELECT i.site, i.on_hand - i.safety_stock AS free, l.lead_days, l.cost_per_unit FROM inventory i "
                             "JOIN lanes l ON l.from_site=i.site AND l.to_site=? WHERE i.sku=?", (po["site"], po["sku"])):
            if row["free"] >= short:
                opts.append({"option": f"transfer_from_{row['site']}", "lead_days": row["lead_days"], "cost_eur": round(short * row["cost_per_unit"], 2)})
        air = c.execute("SELECT * FROM air_freight WHERE sku=?", (po["sku"],)).fetchone()
        if air:
            opts.append({"option": "expedite_air_freight", "lead_days": air["lead_days"], "cost_eur": round(short * air["cost_per_unit"], 2)})
        for alt in c.execute("SELECT * FROM alt_sources WHERE sku=?", (po["sku"],)):
            opts.append({"option": f"alternative_supplier:{alt['supplier']}", "lead_days": alt["lead_days"], "cost_eur": round(short * alt["premium_per_unit"], 2)})
    for o in opts:
        o.update(feasible=o["lead_days"] <= due, covers_shortage=True)
    opts.append({"option": "partial_ship_and_backorder", "lead_days": 0, "cost_eur": round(short * ctx["unit_price"] * SERVICE_PENALTY, 2),
                 "feasible": True, "covers_shortage": False, "note": f"ship {so['qty'] - short} now, {short} when PO arrives (day {po['eta_in_days']})"})
    opts.append({"option": "reschedule_with_customer", "lead_days": 0, "cost_eur": 0, "feasible": True, "covers_shortage": False,
                 "note": f"ask customer to accept delivery on day {po['eta_in_days']}"})
    for o in opts:
        o["approval_required"] = o["cost_eur"] > APPROVAL_LIMIT_EUR or o["option"] == "reschedule_with_customer"
    return {**ctx, "options": opts}


def policy_decision(po_id: str) -> str:
    """The playbook's rule, written as code. Used by the EVALUATION as ground truth — never given to the agent as a tool."""
    r = options(po_id)
    full = [o for o in r["options"] if o["feasible"] and o["covers_shortage"]]
    if full and full[0]["option"] == "monitor":
        return "monitor"
    tier = r["sales_order"]["tier"]
    if full:
        key = (lambda o: (o["lead_days"], o["cost_eur"])) if tier == "A" else (lambda o: (o["cost_eur"], o["lead_days"]))
        return min(full, key=key)["option"]
    return "partial_ship_and_backorder" if tier == "A" else "reschedule_with_customer"


if __name__ == "__main__":
    with db() as c:
        pos = [r[0] for r in c.execute("SELECT po_id FROM purchase_orders ORDER BY po_id")]
    for p in pos:
        r = options(p)
        so = r["sales_order"]
        print(f"\n{p} → {so['so_id']} {so['customer']} (tier {so['tier']}) {so['qty']}x{r['po']['sku']} @ {r['po']['site']} due day {so['due_in_days']} · "
              f"available {r['site_available']} · short {r['units_short']} · policy → {policy_decision(p)}")
        for o in r["options"]:
            print(f"    {'✓' if o['feasible'] else '✗'} {o['option']:<40} {o['lead_days']}d  €{o['cost_eur']:>9,.2f}  {'APPROVAL' if o['approval_required'] else ''}")
