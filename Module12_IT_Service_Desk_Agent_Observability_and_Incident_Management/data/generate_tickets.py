"""Creates data/tickets.jsonl: 120 synthetic IT service-desk tickets with true category and priority (for the quality SLI)."""
import json
import random
from pathlib import Path

random.seed(12)
T = {
    "access": [("I forgot my password and I'm locked out of my laptop", "P3"), ("My account is locked after too many login attempts", "P3"),
               ("I need access to the Finance shared drive", "P4"), ("MFA app does not show codes on my new phone", "P3")],
    "network": [("VPN keeps disconnecting every 5 minutes", "P3"), ("No internet on the 3rd floor in Turnhout office", "P2"),
                ("Wi-Fi is very slow in meeting room Kempen", "P4"), ("Whole Geel site cannot reach the ERP system", "P1")],
    "hardware": [("My laptop screen is flickering", "P4"), ("Printer on floor 2 is jammed", "P4"), ("Docking station not detecting monitors", "P4"),
                 ("Laptop does not boot after update", "P2")],
    "software": [("Outlook crashes when I open attachments", "P3"), ("Teams has no sound in meetings", "P3"), ("Excel add-in for SAP is missing", "P3"),
                 ("I need Visio installed", "P4")],
    "security": [("I clicked a link in a suspicious email and entered my password", "P1"), ("My laptop was stolen from my car", "P1"),
                 ("I received a strange MFA prompt I did not request", "P2")],
}
rows = []
for i in range(120):
    cat = random.choices(list(T), weights=[30, 20, 20, 20, 10])[0]
    text, prio = random.choice(T[cat])
    rows.append({"ticket_id": f"INC{70000 + i}", "user": f"user{random.randint(1, 400):03d}", "text": text, "true_category": cat, "true_priority": prio})
p = Path(__file__).parent / "tickets.jsonl"
p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
print(f"written {p.name}: {len(rows)} tickets")
