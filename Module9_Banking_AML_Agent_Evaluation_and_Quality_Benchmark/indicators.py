"""Deterministic typology indicators: the AML guide's rules written as code. Used by the v2 agent and as the 'oracle' check."""
from __future__ import annotations

from datetime import date


def _d(s):
    return date.fromisoformat(s)


def compute(alert: dict) -> dict:
    txs, inc = alert["transactions"], alert["customer"]["declared_monthly_income_eur"]
    hr = set(alert["high_risk_countries"])
    found: dict[str, list[str]] = {}
    s = [t["txn_id"] for t in txs if t["channel"] == "cash" and t["direction"] == "in" and 9000 <= t["amount_eur"] < 10000]
    if len(s) >= 3:
        found["structuring"] = s
    rapid = []
    for t in txs:
        if t["direction"] == "in" and t["amount_eur"] >= 20000:
            for o in txs:
                if o["direction"] == "out" and 0 <= (_d(o["date"]) - _d(t["date"])).days <= 2 and .9 <= o["amount_eur"] / t["amount_eur"] <= 1.0:
                    rapid += [t["txn_id"], o["txn_id"]]
    if rapid:
        found["rapid_movement"] = rapid
    h = [t["txn_id"] for t in txs if t["country"] in hr]
    if h:
        found["high_risk_jurisdiction"] = h
    m = [t["txn_id"] for t in txs if t["direction"] == "in" and t["channel"] != "cash" and t["amount_eur"] > inc and t["txn_id"] not in rapid
         and t["counterparty"] not in ("Employer NV",) and not t["counterparty"].startswith("Notaris")]
    if len(m) >= 3:
        found["income_mismatch"] = m
    return found


def disposition(typologies) -> str:
    t = set(typologies)
    return "escalate_sar" if "structuring" in t or len(t) >= 2 else "request_info" if t else "close_false_positive"


def summary(alert: dict) -> str:
    f = compute(alert)
    inflow = sum(t["amount_eur"] for t in alert["transactions"] if t["direction"] == "in")
    lines = [f"30-day inflow {inflow:,.0f} EUR = {inflow / alert['customer']['declared_monthly_income_eur']:.1f}x declared monthly income"]
    lines += [f"{k}: {', '.join(v)}" for k, v in f.items()] or ["no typology rule fired"]
    return "\n".join(lines)


if __name__ == "__main__":
    import json
    from pathlib import Path
    bad = 0
    for a in map(json.loads, (Path(__file__).parent / "data" / "alerts.jsonl").read_text().splitlines()):
        f = compute(a)
        if sorted(f) != a["golden"]["typologies"]:
            bad += 1
            print(a["alert_id"], "golden", a["golden"]["typologies"], "rules", sorted(f))
    print("indicator rules disagree with golden labels on", bad, "alerts")
