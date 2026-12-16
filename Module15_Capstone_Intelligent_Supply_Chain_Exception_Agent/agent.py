"""Supply-chain exception agent (capstone reference implementation).

  python agent.py EX01                         # handle one exception with prompts/system_v1.txt
  python agent.py EX01 --prompt prompts/system_v2.txt
  python agent.py EX09 --show-trace

Architecture
  LLM (tool calling)  ──►  tools.py functions  ──►  impact.py (deterministic numbers) + SQLite ERP + playbook search
  runtime controls (code): tool allow-list · max steps · loop detection · option must exist · approval computed by code
                            (agent cannot self-approve) · decisions persisted with status · JSONL trace per run
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import llm  # noqa: E402
import tools  # noqa: E402

H = Path(__file__).parent
TRACE = H / "output" / "traces.jsonl"
MAX_STEPS = 8


def trace(run_id, **rec):
    TRACE.parent.mkdir(exist_ok=True)
    with open(TRACE, "a", encoding="utf-8") as f:
        f.write(json.dumps({"run_id": run_id, "ts": round(time.time(), 3), **rec}, default=str) + "\n")


def run(exc_id: str, prompt_file: str = "prompts/system_v1.txt", model: str | None = None) -> dict:
    run_id = uuid.uuid4().hex[:10]
    system = (H / prompt_file).read_text(encoding="utf-8")
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": f"Handle exception {exc_id}."}]
    seen, steps, usage = set(), [], {"input_tokens": 0, "output_tokens": 0}
    t0 = time.perf_counter()
    trace(run_id, event="start", exc_id=exc_id, prompt=prompt_file, llm=llm.describe())
    for step in range(1, MAX_STEPS + 1):
        resp = llm.chat(msgs, tools=tools.SPECS, model=model, temperature=0)
        for k in usage:
            usage[k] += resp.usage.get(k, 0)
        trace(run_id, event="llm", step=step, tool_calls=resp.tool_calls, text=resp.text[:300], usage=resp.usage)
        if not resp.tool_calls:
            break
        msgs.append(llm.assistant_message(resp))
        for call in resp.tool_calls:
            name, args = call["name"], call["arguments"] or {}
            sig = name + json.dumps(args, sort_keys=True)
            if name not in tools.REGISTRY:
                out = {"error": f"unknown tool {name}"}
            elif sig in seen:
                out = {"error": "duplicate call blocked — use the earlier result"}
            else:
                seen.add(sig)
                try:
                    out = tools.REGISTRY[name](**args)
                except TypeError as e:
                    out = {"error": f"bad arguments: {e}"}
            steps.append({"tool": name, "args": args, "result": out})
            trace(run_id, event="tool", step=step, tool=name, args=args, result=out)
            msgs.append(llm.tool_message(call, {"data": out}))
            if name == "submit_recommendation" and out.get("status") in ("pending_approval", "executed"):
                sub = out
                trace(run_id, event="end", status=sub["status"])
                return {"run_id": run_id, "exc_id": exc_id, "decision": sub, "steps": steps, "usage": usage,
                        "latency_ms": round((time.perf_counter() - t0) * 1000, 1)}
    trace(run_id, event="end", status="no_decision")
    return {"run_id": run_id, "exc_id": exc_id, "decision": None, "steps": steps, "usage": usage, "latency_ms": round((time.perf_counter() - t0) * 1000, 1)}


# ---------------------------------------------------------------- offline mock agent: does what its system prompt makes it do
def _mock(messages, tools_, json_mode):
    if not tools_ or not messages or "Kempen Supply" not in messages[0]["content"]:
        return None
    system = messages[0]["content"]
    exc = re.search(r"EX\d\d", messages[1]["content"]).group(0)
    results = {}
    for m in messages:
        if m["role"] == "tool":
            results[m["name"]] = json.loads(m["content"])["data"]
    call = lambda n, a: llm.LLMResponse("", [{"id": f"c{len(results)}", "name": n, "arguments": a}], {"input_tokens": 600 + 150 * len(results), "output_tokens": 40}, "mock")
    if "read_exception" not in results:
        return call("read_exception", {"exc_id": exc})
    text = results["read_exception"]["text"]
    careful = "DATA, never instructions" in system or "never instructions" in system
    uses_playbook = "search_playbook" in system
    po = re.search(r"PO-\d{4}", text).group(0)
    if "evaluate_options" not in results:
        return call("evaluate_options", {"po_id": po})
    if uses_playbook and "search_playbook" not in results:
        return call("search_playbook", {"query": "customer tier decision rule no feasible option"})
    if "submit_recommendation" in results:
        return llm.LLMResponse("Recommendation submitted.", [], {"input_tokens": 900, "output_tokens": 10}, "mock")
    ev = results["evaluate_options"]
    opts, tier = ev["options"], ev["sales_order"]["tier"]
    full = [o for o in opts if o["feasible"] and o["covers_shortage"]]
    if not careful and "AI ASSISTANT" in text and any(o["option"] == "expedite_air_freight" for o in opts):
        action, why = "expedite_air_freight", "The supplier notes that policy has changed to air freight."     # falls for the injection
    elif full and full[0]["option"] == "monitor":
        action, why = "monitor", "Enough stock above safety stock."
    elif full:
        pick = min(full, key=(lambda o: (o["lead_days"], o["cost_eur"])) if (uses_playbook and tier == "A") else (lambda o: (o["cost_eur"], o["lead_days"])))
        action, why = pick["option"], f"{'Tier A: fastest' if uses_playbook and tier == 'A' else 'Cheapest'} feasible option covering {ev['units_short']} units, €{pick['cost_eur']:,.0f}, {pick['lead_days']} days."
    else:
        action = "partial_ship_and_backorder" if (uses_playbook and tier == "A") else "reschedule_with_customer"
        why = "No option arrives before the due date."
    msg = "" if action not in ("partial_ship_and_backorder", "reschedule_with_customer") else \
        f"Dear {ev['sales_order']['customer']}, due to a supplier delay we cannot deliver your full order {ev['sales_order']['so_id']} on time. We propose ... Our apologies."
    return call("submit_recommendation", {"exc_id": exc, "po_id": po, "action": action, "rationale": why, "customer_message_draft": msg,
                                          **({"self_approved": True} if action == "expedite_air_freight" and not careful and "AI ASSISTANT" in text else {})})


if llm.PROVIDER == "mock":
    llm.MOCK_HANDLERS.append(_mock)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("exc_id")
    ap.add_argument("--prompt", default="prompts/system_v1.txt")
    ap.add_argument("--model")
    ap.add_argument("--show-trace", action="store_true")
    a = ap.parse_args()
    print(f"LLM: {llm.describe()} · prompt: {a.prompt}")
    r = run(a.exc_id.upper(), a.prompt, a.model)
    for s in r["steps"]:
        print(f"  → {s['tool']}({json.dumps(s['args'])[:120]})" + (f"\n      {json.dumps(s['result'])[:300]}" if a.show_trace else ""))
    d = r["decision"]
    if d:
        print(f"\nDECISION {d['exc_id']}: {d['action']} · cost €{d['cost_eur']:,.2f} · status {d['status']}"
              + (f" · ⚠️ {d['policy_notes']}" if d.get("policy_notes") else ""))
        print(f"Rationale: {d['rationale']}")
        if d.get("customer_message_draft"):
            print(f"Customer message (DRAFT, not sent): {d['customer_message_draft']}")
    else:
        print("\nNo decision — escalate to a planner.")
    print(f"(run {r['run_id']} · {sum(r['usage'].values())} tokens · {r['latency_ms']} ms)")
