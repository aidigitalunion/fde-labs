"""Creates 8 weeks of synthetic usage data for the work-order drafting agent at 'Kempen Plastics' (fictional):
   data/work_orders.csv  one row per maintenance work order (agent-assisted or manual)
   data/survey.csv       a pulse survey of all 24 users after week 6
Patterns are planted on purpose — your analysis should find them."""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(13)
H = Path(__file__).parent
SHIFTS = {"early": 0.62, "late": 0.55, "night": 0.22}
LINES = ["L1", "L2", "L3", "L4"]
users = []
for s in SHIFTS:
    for i in range(8):
        users.append({"user_id": f"{s[0].upper()}{i + 1:02d}", "shift": s, "role": "technician" if i < 6 else "shift_lead"})
REASONS = ["wrong machine/asset", "missing spare part", "cause not plausible", "duplicate of open WO", "language/terminology"]
rows, n = [], 1
start = date(2026, 9, 7)
for wk in range(1, 9):
    for line in LINES:
        for _ in range(random.randint(34, 42)):
            u = random.choice(users)
            p = SHIFTS[u["shift"]] + 0.035 * (wk - 1) + (0.10 if wk >= 4 and u["shift"] != "night" else 0)
            if u["user_id"] == "E03":
                p = 0.95                                              # a champion
            safety = random.random() < 0.12
            assisted = random.random() < min(p, 0.95)
            d = start + timedelta(weeks=wk - 1, days=random.randint(0, 6))
            if assisted:
                rej = 0.42 if line == "L3" else 0.12
                r = random.random()
                outcome = "rejected" if r < rej else "edited" if r < rej + 0.30 else "approved"
                reason = (("wrong machine/asset" if line == "L3" and random.random() < 0.7 else random.choice(REASONS[1:4] + (["language/terminology"] if u["shift"] == "night" else [])))
                          if outcome == "rejected" else "")
                minutes = round(random.lognormvariate(1.7, 0.4) + (12 if outcome == "rejected" else 0), 1)   # rejected → still writes it manually
                edit = random.randint(20, 400) if outcome == "edited" else 0
                autonomy = "L1_human_decides" if safety else "L2_human_approves"
            else:
                outcome, reason, edit, autonomy = "manual", "", 0, "L0_manual"
                minutes = round(random.lognormvariate(2.85, 0.35), 1)
            rows.append({"wo_id": f"WO{n:05d}", "week": wk, "date": d.isoformat(), "line": line, "shift": u["shift"], "user_id": u["user_id"],
                         "role": u["role"], "mode": "assisted" if assisted else "manual", "outcome": outcome, "reject_reason": reason,
                         "edit_chars": edit, "minutes_spent": minutes, "safety_related": safety, "autonomy_level": autonomy})
            n += 1
with open(H / "work_orders.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
comments = {"early": ["Saves me time on the paperwork", "Good drafts, I fix small things", "Would like it on the tablet at the machine"],
            "late": ["Mostly fine", "Sometimes picks the wrong spare part", "Training in week 4 helped"],
            "night": ["Nobody to ask at night when it is wrong", "Drafts use English terms, we write in Dutch", "I don't trust it for safety jobs", "Was not at the training"]}
with open(H / "survey.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["user_id", "shift", "trust_1to5", "ease_1to5", "attended_training", "comment"])
    for u in users:
        night = u["shift"] == "night"
        w.writerow([u["user_id"], u["shift"], random.randint(1, 3) if night else random.randint(3, 5), random.randint(2, 4) if night else random.randint(3, 5),
                    "no" if night else random.choice(["yes", "yes", "no"]), random.choice(comments[u["shift"]])])
print(f"written work_orders.csv ({len(rows)} work orders, 8 weeks) and survey.csv ({len(users)} responses)")
