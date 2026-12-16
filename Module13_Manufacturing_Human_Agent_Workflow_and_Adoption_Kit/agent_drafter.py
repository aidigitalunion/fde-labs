"""Work-order drafting agent + workflow router.

The LLM drafts a maintenance work order from a machine alarm and the operator's note.
CODE (not the model) decides the autonomy level and the reviewer from workflow.yaml, with a deterministic safety override.

  python agent_drafter.py                 # drafts all alarms in data/alarms.csv into the review queue
  python agent_drafter.py --alarm A1003   # one alarm, printed
  python agent_drafter.py --queue         # show the queue
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import llm  # noqa: E402

H = Path(__file__).parent
DB = H / "output" / "workflow.db"
SCHEMA = ('{"asset_id": "IMM-104", "category": "corrective|preventive|inspection", "problem": "...", "probable_cause": "...", '
          '"actions": ["step 1", "step 2"], "spare_parts": ["..."], "priority": "P1|P2|P3", "safety_related": false}')
PROMPT = """You draft maintenance work orders for an injection-moulding plant. Use plain, short sentences a technician understands.
P1 = line stopped or safety risk, P2 = degraded production, P3 = can wait for planned maintenance.
Alarm: {alarm_code} on {machine} (line {line}).
Operator note: {operator_note}"""


def wf() -> dict:
    return yaml.safe_load((H / "workflow.yaml").read_text(encoding="utf-8"))


def route(draft: dict, note: str) -> dict:
    """Apply workflow rules in code. Returns autonomy level, reviewer and the rule that matched."""
    w = wf()
    text = (note + " " + draft.get("problem", "")).lower()
    forced = [k for k in w["safety_keywords"] if k in text]
    if forced:
        draft["safety_related"] = True
    for rule in w["rules"]:
        if all(draft.get(k) == v for k, v in rule["when"].items()):
            return {"autonomy": rule["autonomy"], "reviewer": rule["reviewer"], "rule": rule["name"],
                    "safety_override": forced, "sla_minutes": rule.get("sla_minutes")}
    raise ValueError("no workflow rule matched — add a default rule")


def db():
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("""CREATE TABLE IF NOT EXISTS queue (wo_id TEXT PRIMARY KEY, alarm_id TEXT, created TEXT, draft TEXT, autonomy TEXT,
                   reviewer TEXT, rule TEXT, status TEXT, decided_by TEXT, decided_at TEXT, decision TEXT, reason TEXT, final TEXT)""")
    return con


def draft_alarm(alarm: dict) -> dict:
    d = llm.chat_json(PROMPT.format(**alarm), schema_hint=SCHEMA, system="You return only JSON.")
    d.setdefault("asset_id", alarm["machine"].split()[0])
    r = route(d, alarm["operator_note"])
    status = "released" if r["autonomy"] == "L3_auto_with_audit" else "pending"
    with db() as con:
        wo = f"WO-{alarm['alarm_id'][1:]}"
        con.execute("INSERT OR REPLACE INTO queue (wo_id, alarm_id, created, draft, autonomy, reviewer, rule, status) VALUES (?,?,?,?,?,?,?,?)",
                    (wo, alarm["alarm_id"], datetime.now().isoformat(timespec="seconds"), json.dumps(d), r["autonomy"], r["reviewer"], r["rule"], status))
    return {"wo_id": wo, "draft": d, **r, "status": status}


def alarms() -> dict:
    with open(H / "data" / "alarms.csv", encoding="utf-8") as f:
        return {a["alarm_id"]: a for a in csv.DictReader(f)}


# ---------------------------------------------------------------- offline mock: a plausible but imperfect drafter
def _mock(messages, tools, json_mode):
    u = messages[-1]["content"] if messages else ""
    if "maintenance work orders" not in u:
        return None
    m = re.search(r"Alarm: (.+?) on (\S+) .*?\(line (L\d)\)\.\nOperator note: (.+?)\n\nReturn JSON", u, re.S)
    code, machine, line, note = m.groups()
    nl = note.lower()
    prev = "preventive" in nl or "scheduled" in nl
    prio = "P1" if "standing still" in nl or "stops" in nl else "P3" if prev else "P2"
    asset = machine if line != "L3" else machine.replace("3", "2", 1)      # line 3 asset ids are mapped wrongly in the source system
    d = {"asset_id": asset, "category": "preventive" if prev else "corrective", "problem": f"{code}: {note.split('.')[0]}",
         "probable_cause": "worn component" if "worn" in nl else "to be diagnosed on site",
         "actions": ["Inspect the machine", "Replace faulty part", "Test run 10 cycles"] if not prev else ["Replace filter", "Log in CMMS"],
         "spare_parts": ["vacuum cups"] if "vacuum" in nl else (["filter set"] if prev else []), "priority": prio,
         "safety_related": "safety" in nl}           # the model only recognises the word 'safety' — code adds the keyword override
    return llm.LLMResponse(json.dumps(d), [], {"input_tokens": len(u) // 4, "output_tokens": 120}, "mock")


if llm.PROVIDER == "mock":
    llm.MOCK_HANDLERS.append(_mock)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--alarm")
    ap.add_argument("--queue", action="store_true")
    a = ap.parse_args()
    if a.queue:
        for r in db().execute("SELECT wo_id, autonomy, reviewer, status, decision FROM queue ORDER BY wo_id"):
            print(" | ".join(str(x) for x in r))
        raise SystemExit
    todo = [alarms()[a.alarm.upper()]] if a.alarm else list(alarms().values())
    print(f"LLM: {llm.describe()}")
    for al in todo:
        r = draft_alarm(al)
        flag = f" ⚠️ safety override: {r['safety_override']}" if r["safety_override"] else ""
        print(f"{r['wo_id']}  {r['draft'].get('priority')}  {r['autonomy']:<20} → {r['reviewer']:<20} [{r['rule']}]  status={r['status']}{flag}")
        if a.alarm:
            print(json.dumps(r["draft"], indent=2))
