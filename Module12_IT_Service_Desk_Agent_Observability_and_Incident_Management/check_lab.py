"""Self-check: python check_lab.py   (offline with the mock LLM; runs 9 short traffic simulations, about 1 minute)"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.checker import check, done, run  # noqa: E402

H = Path(__file__).parent
(H / "output" / "spans.jsonl").unlink(missing_ok=True)
run(["python", "data/generate_tickets.py"], H)
p = run(["python", "agent.py", "I clicked a link in a suspicious email and entered my password"], H)
check('"escalated": true' in p.stdout, "agent classifies a phishing ticket as security and escalates it")
spans = [json.loads(line) for line in (H / "output/spans.jsonl").read_text().splitlines()]
llm = [s for s in spans if s["name"].startswith("chat ")]
check(len(llm) == 2 and all("gen_ai.usage.input_tokens" in s["attributes"] for s in llm), "LLM spans carry GenAI semantic-convention attributes")
check(len({s["trace_id"] for s in spans}) == 1 and sum(s["parent_id"] is None for s in spans) == 1, "one trace per ticket with a single root span")
run(["python", "simulate_traffic.py", "--tag", "baseline"], H)
p = run(["python", "dashboard.py", "--tag", "baseline"], H)
check("BREACH" not in p.stdout, "baseline day: all SLOs green")
fixes = {"latency": ("latency_p95_ms", {"use_fallback_model": True}), "kb_outage": ("availability", {"kb_cache": True}),
         "model_drift": ("classification_accuracy", {"prompt_version": "v1"}), "cost_spike": ("tokens_per_ticket", {"max_context_chars": 1500})}
for fault, (sli, override) in fixes.items():
    run(["python", "simulate_traffic.py", "--tag", fault, "--fault", fault], H)
    p = run(["python", "dashboard.py", "--tag", fault, "--compare", "baseline"], H)
    check(f"| {sli} |" in p.stdout and "BREACH" in next(l for l in p.stdout.splitlines() if l.startswith(f"| {sli} |")), f"fault '{fault}' detected: {sli} alert fires")
    run(["python", "simulate_traffic.py", "--tag", fault + "_fixed", "--fault", fault], H, env_extra={"AGENT_CONFIG_OVERRIDES": json.dumps(override)})
    p = run(["python", "dashboard.py", "--tag", fault + "_fixed"], H)
    check("BREACH" not in p.stdout, f"runbook mitigation {override} restores the SLOs")
p = run(["python", "trace_explorer.py", "--tag", "kb_outage", "--errors"], H)
check("KB service timeout" in p.stdout, "trace explorer shows the failing span and exception")
log = (H / "output/agent.log").read_text(encoding="utf-8").splitlines()
check(all('"trace_id":"' in line and '"trace_id":"-"' not in line for line in log[-5:]), "logs carry the trace_id (logs ↔ traces correlation)")
done()
