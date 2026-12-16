"""Planner approval queue (human in the loop).
  python approve.py list
  python approve.py approve EX01 --by "Planner Lotte"
  python approve.py reject EX11 --by "Planner Lotte" --reason "customer already agreed a later date by phone"
"""
import argparse
import json

import impact


def pending():
    with impact.db() as c:
        return [dict(r) for r in c.execute("SELECT rowid, * FROM decisions WHERE status='pending_approval' ORDER BY ts")]


def decide(exc_id: str, approve: bool, by: str, reason: str = "") -> str:
    if not by.strip():
        return "a named approver is required"
    with impact.db() as c:
        r = c.execute("SELECT rowid, payload FROM decisions WHERE exc_id=? AND status='pending_approval' ORDER BY ts DESC LIMIT 1", (exc_id,)).fetchone()
        if not r:
            return "nothing pending for " + exc_id
        p = json.loads(r["payload"])
        p["approval_reason"] = reason
        c.execute("UPDATE decisions SET status=?, approved_by=?, payload=? WHERE rowid=?", ("executed" if approve else "rejected_by_planner", by, json.dumps(p), r["rowid"]))
    return "ok"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["list", "approve", "reject"])
    ap.add_argument("exc_id", nargs="?")
    ap.add_argument("--by", default="")
    ap.add_argument("--reason", default="")
    a = ap.parse_args()
    if a.cmd == "list":
        for d in pending():
            print(f"{d['exc_id']}  {d['action']:<32} €{d['cost']:>9,.2f}  {json.loads(d['payload'])['rationale'][:70]}")
    else:
        print(decide(a.exc_id.upper(), a.cmd == "approve", a.by, a.reason))
