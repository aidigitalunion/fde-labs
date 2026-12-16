"""Show the last agent run (or a given run id) from output/traces.jsonl, plus the server audit log.
  python show_trace.py            # last run
  python show_trace.py 3c86c0087f # specific run
"""
import json
import sqlite3
import sys
from pathlib import Path

H = Path(__file__).parent
recs = [json.loads(l) for l in (H / "output" / "traces.jsonl").read_text(encoding="utf-8").splitlines()]
rid = sys.argv[1] if len(sys.argv) > 1 else recs[-1]["run_id"]
for r in (r for r in recs if r["run_id"] == rid):
    e = r["event"]
    if e == "start":
        print(f"RUN {rid}  invoice={r['invoice_id']}  {r['model']}")
    elif e == "llm":
        calls = ", ".join(c["name"] for c in r["tool_calls"]) or "(final answer)"
        print(f"  step {r['step']} LLM  → {calls}  [{r.get('input_tokens')}/{r.get('output_tokens')} tokens, {r.get('latency_ms')} ms]")
    elif e == "tool":
        print(f"         tool {r['tool']}({json.dumps(r['args'])}) → {json.dumps(r['result'])[:120]}")
    elif e == "approval":
        print(f"         🔐 approval {r['args'].get('amount_eur')} EUR → {r['decision']}")
    elif e == "end":
        print(f"  END {r['status']}: {r.get('answer', '')}")
print("\nServer audit log (latest 10):")
for row in sqlite3.connect(H / "data" / "erp.db").execute("select ts, tool, outcome from audit_log order by rowid desc limit 10"):
    print("  ", *row)
