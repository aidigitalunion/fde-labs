"""Generates the synthetic complaint-handling event log (data/ticket_events.csv). Deterministic (seed 7)."""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(7)
OUT = Path(__file__).parent / "ticket_events.csv"
CHANNELS = ["phone", "email", "chat", "shop"]
CATEGORIES = {"billing dispute": 0.38, "network outage": 0.22, "contract change": 0.18, "device repair": 0.12, "roaming charge": 0.10}
AGENTS = [f"agent_{i:02d}" for i in range(1, 25)]


def variant(cat):
    v = ["Complaint received", "Register ticket", "Classify complaint"]
    if random.random() < 0.31:  # misclassification -> rework loop
        v += ["Transfer to other team", "Classify complaint"]
    if cat in ("billing dispute", "roaming charge"):
        v += ["Check billing history"]
        if random.random() < 0.45:
            v += ["Request info from customer", "Customer info received"]
        v += ["Calculate credit"]
        if random.random() < 0.28:
            v += ["Supervisor approval"]
    elif cat == "network outage":
        v += ["Check network status", "Create field ticket" if random.random() < 0.3 else "Check network status"]
    elif cat == "device repair":
        v += ["Create repair order", "Device returned"]
    else:
        v += ["Update contract"]
    if random.random() < 0.17:
        v += ["Customer calls again", "Check ticket status"]
    v += ["Send resolution", "Close ticket"]
    if random.random() < 0.08:
        v += ["Reopen ticket", "Send resolution", "Close ticket"]
    return v


WAIT = {  # mean hours before each activity starts
    "Register ticket": 0.3, "Classify complaint": 2.0, "Transfer to other team": 6.0, "Check billing history": 5.0,
    "Request info from customer": 3.0, "Customer info received": 30.0, "Calculate credit": 4.0, "Supervisor approval": 20.0,
    "Check network status": 1.5, "Create field ticket": 3.0, "Create repair order": 2.0, "Device returned": 96.0,
    "Update contract": 8.0, "Customer calls again": 24.0, "Check ticket status": 0.5, "Send resolution": 6.0,
    "Close ticket": 1.0, "Reopen ticket": 48.0}

rows, start = [], datetime(2026, 9, 1, 8)
for i in range(1, 801):
    cat = random.choices(list(CATEGORIES), weights=list(CATEGORIES.values()))[0]
    t = start + timedelta(hours=random.uniform(0, 24 * 60))
    ch = random.choice(CHANNELS)
    for act in variant(cat):
        if act != "Complaint received":
            t += timedelta(hours=random.expovariate(1 / WAIT[act]))
        res = "customer" if act in ("Complaint received", "Customer info received", "Customer calls again") else (
            "supervisor" if act == "Supervisor approval" else random.choice(AGENTS))
        rows.append([f"C{i:04d}", act, t.strftime("%Y-%m-%d %H:%M:%S"), res, ch, cat])
with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["case_id", "activity", "timestamp", "resource", "channel", "category"]); w.writerows(rows)
print(f"written {OUT.name}: {len(rows)} events, 800 cases")
