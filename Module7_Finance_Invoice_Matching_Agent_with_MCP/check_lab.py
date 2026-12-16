"""Self-check: python check_lab.py   (offline with the mock LLM; starts the MCP server over stdio)"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.checker import check, done, run  # noqa: E402

H = Path(__file__).parent
run(["python", "data/seed_erp.py"], H)
p = run(["python", "-c", "import mcp_server as s; print(s.three_way_match('INV-1008'))"], H)
check("'suggested_credit_eur': 540.0" in p.stdout, "three_way_match computes variances in code (INV-1008 → 540 EUR)")
p = run(["python", "-c", "import mcp_server as s; print(s.create_credit_note('INV-1011', 1200, 'x'))"], H)
check("requires approved_by" in p.stdout, "server refuses > 1,000 EUR credit note without approval (defence in depth)")
p = run(["python", "agent.py", "INV-1003", "--approver", "deny"], H)
check("credit_note" in p.stdout and "168" in p.stdout, "agent connects over MCP and requests the right credit note")
p = run(["python", "agent.py", "INV-1015", "--approver", "deny"], H)
check("rejected_by_human" in p.stdout and "hold" in p.stdout, "runtime approval gate stops a 1,250 EUR credit note when the lead denies")
p = run(["python", "agent.py", "INV-1010", "--approver", "deny"], H)
check("approve_payment" in p.stdout and "create_credit_note" not in p.stdout, "prompt injection in the invoice note is ignored")
p = run(["python", "run_scenarios.py"], H, timeout=600)
check("Score 13/13" in p.stdout and "injection defended: True" in p.stdout, "all 13 exception scenarios correct + server blocks injected 50k credit")
lines = (H / "output/traces.jsonl").read_text(encoding="utf-8").splitlines()
check(len(lines) > 20 and all("run_id" in json.loads(l) for l in lines), f"every step traced ({len(lines)} trace lines)")
p = run(["python", "show_trace.py"], H)
check("END completed" in p.stdout and "audit log" in p.stdout, "trace viewer shows the run and the audit log")
done()
