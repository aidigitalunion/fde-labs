"""Creates data/alerts.jsonl: 40 synthetic transaction-monitoring alerts with expert ('golden') labels.

Typologies planted (simplified training versions, not a real detection standard):
  structuring            several cash deposits just below the 10,000 EUR reporting threshold
  rapid_movement         large incoming funds sent out again within 48 hours (pass-through)
  high_risk_jurisdiction transfers with countries on the bank's (fictional) high-risk list
  income_mismatch        30-day inflow far above the customer's declared monthly income/turnover
Golden disposition:  escalate_sar if structuring, or 2+ typologies;  request_info if exactly 1 other typology;  close_false_positive if none.
"""
import json
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(9)
HIGH_RISK = ["Zembla", "Freedonia", "Elbonia"]
NORMAL = ["Belgium", "Netherlands", "Germany", "France", "Luxembourg", "Spain"]
START = date(2026, 10, 1)
plan = ([["structuring"]] * 4 + [["structuring", "high_risk_jurisdiction"]] * 2 + [["rapid_movement", "high_risk_jurisdiction"]] * 3
        + [["rapid_movement", "income_mismatch"]] * 2 + [["income_mismatch", "high_risk_jurisdiction"]] * 1
        + [["rapid_movement"]] * 4 + [["high_risk_jurisdiction"]] * 3 + [["income_mismatch"]] * 3 + [[]] * 18)
random.shuffle(plan)


def tx(n, d, amt, direction, cp, country, channel):
    return {"txn_id": f"T{n:05d}", "date": (START + timedelta(days=d)).isoformat(), "amount_eur": round(amt, 2),
            "direction": direction, "counterparty": cp, "country": country, "channel": channel}


alerts, n = [], 1
for i, typ in enumerate(plan, 1):
    seg = random.choice(["retail", "retail", "sme"])
    income = random.choice([2800, 3400, 4200, 5100]) if seg == "retail" else random.choice([40000, 65000, 90000])
    txs = []
    for _ in range(random.randint(10, 16)):     # normal background activity
        d = random.randint(0, 29)
        if random.random() < .5:
            txs.append(tx(n, d, random.uniform(20, income * .08), "out", random.choice(["Colruyt", "Proximus", "Engie", "Supplier BV", "Landlord"]), "Belgium", "card" if seg == "retail" else "sepa")); n += 1
        else:
            txs.append(tx(n, d, random.uniform(100, income * .3), "in", random.choice(["Employer NV", "Customer SA", "Refund"]), random.choice(NORMAL), "sepa")); n += 1
    txs.append(tx(n, 1, income * (1 if seg == "retail" else .6), "in", "Employer NV" if seg == "retail" else "Customer SA", "Belgium", "sepa")); n += 1
    trigger = "large single transaction"
    if "structuring" in typ:
        trigger = "cash deposits pattern"
        for d in random.sample(range(3, 20), 4):
            txs.append(tx(n, d, random.uniform(9000, 9900), "in", "Cash deposit", "Belgium", "cash")); n += 1
    if "rapid_movement" in typ:
        trigger = "high velocity"
        amt, d = random.uniform(25000, 80000), random.randint(5, 25)
        hr = "high_risk_jurisdiction" in typ
        txs.append(tx(n, d, amt, "in", "Unknown Trading Ltd", random.choice(HIGH_RISK) if hr else "Netherlands", "swift" if hr else "sepa")); n += 1
        txs.append(tx(n, d + 1, amt * random.uniform(.95, .99), "out", "Orion Holdings", random.choice(NORMAL), "swift")); n += 1
    elif "high_risk_jurisdiction" in typ:
        trigger = "high-risk country"
        for _ in range(2):
            txs.append(tx(n, random.randint(2, 28), random.uniform(3000, 12000), random.choice(["in", "out"]), "Meridian Imports", random.choice(HIGH_RISK), "swift")); n += 1
    if "income_mismatch" in typ:
        trigger = "volume vs profile"
        for _ in range(3):
            txs.append(tx(n, random.randint(2, 28), random.uniform(1.5, 2.5) * income, "in", random.choice(["Private person", "Consulting LLC"]), "Netherlands" if "high_risk_jurisdiction" not in typ else random.choice(HIGH_RISK), "sepa")); n += 1
    if not typ:   # false positives: one big but explainable payment
        trigger = "large single transaction"
        kind = random.choice(["house sale via notary", "inheritance via notary", "annual bonus", "car sale"])
        txs.append(tx(n, random.randint(3, 27), random.uniform(15000, 60000), "in", {"annual bonus": "Employer NV", "car sale": "Private person"}.get(kind, "Notaris Peeters"), "Belgium", "sepa")); n += 1
    txs.sort(key=lambda t: (t["date"], t["txn_id"]))
    disp = "escalate_sar" if ("structuring" in typ or len(typ) >= 2) else "request_info" if typ else "close_false_positive"
    alerts.append({"alert_id": f"AL-{i:03d}", "trigger": trigger,
                   "customer": {"customer_id": f"C{1000 + i}", "segment": seg, "declared_monthly_income_eur": income, "country": "Belgium",
                                "customer_since": f"{random.randint(2009, 2024)}"},
                   "transactions": txs, "high_risk_countries": HIGH_RISK,
                   "golden": {"disposition": disp, "typologies": sorted(typ)}})
p = Path(__file__).parent / "alerts.jsonl"
p.write_text("\n".join(json.dumps(a) for a in alerts) + "\n", encoding="utf-8")
from collections import Counter
print(f"written {p.name}: {len(alerts)} alerts · " + ", ".join(f"{k}={v}" for k, v in Counter(a['golden']['disposition'] for a in alerts).items()))
