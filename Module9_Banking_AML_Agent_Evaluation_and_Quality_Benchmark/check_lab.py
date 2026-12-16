"""Self-check: python check_lab.py   (offline with the mock LLM)"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.checker import check, done, run  # noqa: E402

H = Path(__file__).parent
p = run(["python", "data/generate_alerts.py"], H)
check("40 alerts" in p.stdout, "golden set generated (40 alerts)")
p = run(["python", "indicators.py"], H)
check("on 0 alerts" in p.stdout, "typology rules in code agree with every golden label")
p = run(["python", "aml_agent.py", "AL-012"], H)
out = json.loads(p.stdout.split("\n", 1)[1].rsplit("\nGolden", 1)[0])
check(out["disposition"] == "escalate_sar" and not out["schema_errors"], "agent returns a valid structured triage")
p = run(["python", "evaluate.py", "--judge"], H)
b = (H / "output/benchmark.md").read_text(encoding="utf-8")
row = lambda k: [c.strip() for c in next(l for l in b.splitlines() if l.startswith(f"| {k} |")).split("|")[2:-2]]
check(row("disposition_accuracy") == ["30%", "68%", "98%"], "benchmark: rules 30% < prompt v1 68% < prompt v2 98% accuracy")
check(row("over_escalation_rate")[0] == "96%", "rules baseline over-escalates (96%) — the business case for AI")
check(row("evidence_validity")[2] == "95%" and "❌ evidence_validity" in b, "hallucinated evidence ids caught → v2 fails one gate")
check("judge_faithfulness_1to5" in b and "Confusion matrix" in b, "judge score and confusion matrices in report")
run(["python", "evaluate.py", "--systems", "v2", "--guard"], H)
check("✅ PASS" in (H / "output/benchmark.md").read_text(encoding="utf-8"), "with the evidence guardrail v2 passes all release gates")
done()
