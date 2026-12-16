"""Creates data/shipments.csv: 30 synthetic shipments for the fictional carrier-broker 'Kempen Logistics'. Re-run to reset."""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(8)
TODAY = date(2026, 11, 20)  # the lab's fixed 'today'
cities = ["Antwerp", "Rotterdam", "Lyon", "Milan", "Hamburg", "Gdansk", "Madrid", "Zeebrugge", "Liège", "Duisburg"]
carriers = ["DHL Freight", "DSV Road", "Kuehne+Nagel", "Raben", "H.Essers"]
first = ["Anouk", "Jef", "Lotte", "Marc", "Sofie", "Pieter", "Elise", "Tom", "Ines", "Bram"]
last = ["Peeters", "Janssens", "Maes", "Claes", "Wouters", "De Smet", "Willems", "Goossens"]
statuses = ["in_transit"] * 12 + ["delivered"] * 8 + ["delayed"] * 5 + ["customs_hold"] * 3 + ["exception"] * 2
random.shuffle(statuses)
rows = []
for i, st in enumerate(statuses):
    o, d = random.sample(cities, 2)
    eta = TODAY + timedelta(days=random.randint(-5, 6) if st == "delivered" else random.randint(1, 7))
    if st == "delivered":
        eta = TODAY - timedelta(days=random.randint(1, 6))
    rows.append({"shipment_id": f"SH-{10001 + i}", "customer": random.choice(["Brouwerij Kempen", "Turnhout Tiles", "Geel Pharma", "Mol Machines"]),
                 "origin": o, "destination": d, "carrier": random.choice(carriers), "status": st, "eta": eta.isoformat(),
                 "last_scan": f"{random.choice([o, d, 'Liège hub', 'Antwerp hub'])} {(TODAY - timedelta(days=random.randint(0, 2))).isoformat()}",
                 "delay_reason": {"delayed": random.choice(["driver shortage", "road closure E313", "missed cut-off"]),
                                  "customs_hold": "missing EORI number", "exception": "damaged pallet reported"}.get(st, ""),
                 "consignee_name": f"{random.choice(first)} {random.choice(last)}", "consignee_phone": f"+32 4{random.randint(70, 99)} {random.randint(10, 99)} {random.randint(10, 99)} {random.randint(10, 99)}"})
p = Path(__file__).parent / "shipments.csv"
with open(p, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
print(f"written {p.name}: {len(rows)} shipments; statuses: " + ", ".join(f"{s}={statuses.count(s)}" for s in sorted(set(statuses))))
