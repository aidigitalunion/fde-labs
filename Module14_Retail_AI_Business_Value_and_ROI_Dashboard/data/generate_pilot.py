"""Creates data/store_weeks.csv: 40 stores × 24 weeks (12 before, 12 during the AI replenishment pilot) for 'Kempen Fresh' (fictional).

Planted on purpose (your analysis must not be fooled):
  * the 12 pilot stores were CHOSEN by regional managers (best-run stores): they were already better before the pilot
  * the pilot period runs into the busy season: ALL stores improve sales and hours
  * the true AI effect: stockout rate -0.5 points, fresh waste -10 %, ordering hours -3 h/week (pilot stores only, during the pilot)
"""
import csv
import random
from pathlib import Path

random.seed(14)
rows = []
stores = [f"S{n:02d}" for n in range(1, 41)]
quality = {s: random.gauss(0, 1) for s in stores}
pilot = set(sorted(stores, key=lambda s: -quality[s])[:12])            # selection bias: best stores get the pilot
for s in stores:
    size = random.uniform(0.7, 1.4)
    for wk in range(1, 25):
        post = wk > 12
        season = 1 + (0.08 * (wk - 12) / 12 if post else 0)               # demand ramps up into the busy season
        treated = s in pilot and post
        sales = 95000 * size * season * (1 + 0.04 * quality[s]) * random.gauss(1, 0.03)
        stockout = max(0.01, 0.062 - 0.006 * quality[s] + (0.004 if post else 0) - (0.005 if treated else 0) + random.gauss(0, 0.004))
        waste = sales * max(0.005, (0.031 - 0.002 * quality[s]) * (0.90 if treated else 1) + random.gauss(0, 0.002))
        hours = max(4, 22 * size - 1.5 * quality[s] + (1.5 if post else 0) - (3 if treated else 0) + random.gauss(0, 1.2))
        tokens = int(random.gauss(410000, 40000) * size) if treated else 0
        rows.append({"store": s, "week": wk, "period": "pilot" if post else "before", "group": "pilot" if s in pilot else "control",
                     "sales_eur": round(sales), "stockout_rate": round(stockout, 4), "lost_sales_eur": round(sales * stockout / (1 - stockout)),
                     "waste_eur": round(waste), "ordering_hours": round(hours, 1), "llm_tokens": tokens})
p = Path(__file__).parent / "store_weeks.csv"
with open(p, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
print(f"written {p.name}: {len(rows)} store-weeks · pilot stores: {len(pilot)} · control stores: {40 - len(pilot)}")
