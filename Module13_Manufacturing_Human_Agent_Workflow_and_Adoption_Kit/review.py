"""Human review step: decisions on drafted work orders (used by review_app.py and from the command line).

  python review.py list
  python review.py decide WO-1002 approve --by E03
  python review.py decide WO-1005 reject --by E07 --reason "wrong machine/asset"
  python review.py decide WO-1003 approve --by E07            # refused: safety job needs --safety-checked
"""
import argparse
import json
from datetime import datetime

from agent_drafter import db

REASONS = ["wrong machine/asset", "missing spare part", "cause not plausible", "duplicate of open WO", "language/terminology", "other"]


def pending(reviewer: str | None = None):
    q = "SELECT wo_id, alarm_id, draft, autonomy, reviewer, rule, created FROM queue WHERE status='pending'" + (" AND reviewer=?" if reviewer else "")
    return [dict(zip(["wo_id", "alarm_id", "draft", "autonomy", "reviewer", "rule", "created"], r)) for r in db().execute(q, (reviewer,) if reviewer else ())]


def decide(wo_id: str, decision: str, by: str, reason: str = "", final: dict | None = None, safety_checked: bool = False) -> str:
    con = db()
    row = con.execute("SELECT autonomy, status, draft FROM queue WHERE wo_id=?", (wo_id,)).fetchone()
    if not row:
        return "not found"
    autonomy, status, draft = row
    if status != "pending":
        return f"already {status}"
    if decision not in ("approve", "edit", "reject"):
        return "decision must be approve, edit or reject"
    if decision == "reject" and reason not in REASONS:
        return f"a reject needs a reason from {REASONS}"
    if autonomy == "L1_human_decides" and decision != "reject" and not safety_checked:
        return "safety-related: confirm LOTO / safety measures (safety_checked) before releasing"
    with con:
        con.execute("UPDATE queue SET status=?, decided_by=?, decided_at=?, decision=?, reason=?, final=? WHERE wo_id=?",
                    ("rejected" if decision == "reject" else "released", by, datetime.now().isoformat(timespec="seconds"), decision, reason,
                     json.dumps(final or json.loads(draft)), wo_id))
    return "ok"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    d = sub.add_parser("decide")
    d.add_argument("wo_id")
    d.add_argument("decision", choices=["approve", "edit", "reject"])
    d.add_argument("--by", required=True)
    d.add_argument("--reason", default="")
    d.add_argument("--safety-checked", action="store_true")
    a = ap.parse_args()
    if a.cmd == "list":
        for p in pending():
            print(f"{p['wo_id']}  {p['autonomy']:<20} reviewer={p['reviewer']:<12} {json.loads(p['draft']).get('problem', '')[:60]}")
    else:
        print(decide(a.wo_id, a.decision, a.by, a.reason, safety_checked=a.safety_checked))
