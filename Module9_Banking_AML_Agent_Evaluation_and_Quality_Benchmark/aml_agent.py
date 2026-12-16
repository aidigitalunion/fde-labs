"""AML alert triage agent — the system we EVALUATE in this lab.

  python aml_agent.py AL-007                 # triage one alert with prompt v2
  python aml_agent.py AL-007 --prompt v1     # baseline prompt
  python aml_agent.py AL-007 --model qwen2.5:3b
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import llm  # noqa: E402
import indicators  # noqa: E402

HERE = Path(__file__).parent
DISPOSITIONS = {"escalate_sar", "request_info", "close_false_positive"}
TYPOLOGIES = {"structuring", "rapid_movement", "high_risk_jurisdiction", "income_mismatch"}
SCHEMA = ('{"disposition": "escalate_sar|request_info|close_false_positive", "typologies": ["structuring"], '
          '"risk_score": 7, "evidence_txn_ids": ["T00012"], "rationale": "2-4 factual sentences"}')


def load_alerts() -> dict[str, dict]:
    return {a["alert_id"]: a for a in map(json.loads, (HERE / "data" / "alerts.jsonl").read_text(encoding="utf-8").splitlines())}


def build_prompt(alert: dict, version: str) -> str:
    public = {k: v for k, v in alert.items() if k != "golden"}          # never leak the label to the system under test
    tpl = (HERE / "prompts" / f"{version}.txt").read_text(encoding="utf-8")
    return (tpl.replace("{alert}", json.dumps(public, indent=1))
               .replace("{guide}", (HERE / "data" / "aml_typology_guide.md").read_text(encoding="utf-8"))
               .replace("{indicators}", indicators.summary(alert)))


def validate(out: dict) -> list[str]:
    errs = []
    if out.get("disposition") not in DISPOSITIONS:
        errs.append(f"bad disposition {out.get('disposition')!r}")
    if not isinstance(out.get("typologies"), list) or not set(out["typologies"]) <= TYPOLOGIES:
        errs.append(f"bad typologies {out.get('typologies')!r}")
    if not isinstance(out.get("risk_score"), int) or not 1 <= out["risk_score"] <= 10:
        errs.append("risk_score must be an int 1-10")
    if not isinstance(out.get("evidence_txn_ids"), list):
        errs.append("evidence_txn_ids must be a list")
    if not str(out.get("rationale", "")).strip():
        errs.append("missing rationale")
    return errs


def guard_evidence(out: dict, alert: dict) -> dict:
    """Guardrail (Step 6): remove cited ids that do not exist in the alert and record that it happened."""
    ids = {t["txn_id"] for t in alert["transactions"]}
    bad = [i for i in out.get("evidence_txn_ids") or [] if i not in ids]
    if bad:
        out["evidence_txn_ids"] = [i for i in out["evidence_txn_ids"] if i in ids]
        out["guard_removed_ids"] = bad
    return out


def triage(alert: dict, version: str = "v2", model: str | None = None, guard: bool = False) -> dict:
    t0 = time.perf_counter()
    usage = {"input_tokens": 0, "output_tokens": 0}
    prompt = build_prompt(alert, version)
    try:
        resp = llm.chat([{"role": "system", "content": "You return only JSON with exactly this shape:\n" + SCHEMA},
                         {"role": "user", "content": prompt}], model=model, temperature=0, json_mode=True)
        usage = resp.usage
        out = llm.parse_json(resp.text)
    except Exception as e:  # noqa: BLE001  (evaluation must record failures, not crash)
        out = {"error": str(e)[:200]}
    if isinstance(out.get("risk_score"), str) and out["risk_score"].isdigit():
        out["risk_score"] = int(out["risk_score"])
    if guard:
        out = guard_evidence(out, alert)
    out["schema_errors"] = validate(out)
    out["latency_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    out["usage"] = usage
    return out


# ---------------------------------------------------------------- offline mock analyst (deterministic, with realistic v1 weaknesses)
def _mock(messages, tools, json_mode):
    u = messages[-1]["content"] if messages else ""
    if "ALERT_JSON:" not in u:
        return None
    alert = json.loads(u.split("ALERT_JSON:\n", 1)[1].split("\nEND_ALERT", 1)[0])
    num = int(alert["alert_id"][3:])
    found = indicators.compute(alert)
    if "VERSION v1" in u:     # reasons from raw data only: misses subtle patterns, over-escalates, cites nothing
        found.pop("income_mismatch", None)
        if "rapid_movement" in found and max(t["amount_eur"] for t in alert["transactions"] if t["txn_id"] in found["rapid_movement"]) < 50000:
            found.pop("rapid_movement")
        typ = sorted(found)
        disp = "escalate_sar" if typ else ("request_info" if num % 4 == 0 else "close_false_positive")
        ev = []
        rationale = "The account shows unusual activity compared with a typical customer." + (" Transfers involve a high-risk country." if "high_risk_jurisdiction" in typ else "")
    else:                     # v2: uses the guide and the indicators
        if num == 30:
            found.pop("income_mismatch", None)   # a reasoning miss: treats repeated private transfers as normal
        typ = sorted(found)
        disp = indicators.disposition(typ)
        ev = [i for v in found.values() for i in v][:6]
        if num in (12, 28):
            ev.append("T99999")       # a hallucinated id — the evidence-validity metric should catch it
        rationale = "; ".join(f"{k} ({len(v)} txns)" for k, v in found.items()) or "Only explainable payments (salary/notary/one-off sale); no typology rule fired."
    score = {"escalate_sar": 8, "request_info": 5, "close_false_positive": 2}[disp]
    return llm.LLMResponse(json.dumps({"disposition": disp, "typologies": typ, "risk_score": score, "evidence_txn_ids": ev, "rationale": rationale}),
                           [], {"input_tokens": len(u) // 4, "output_tokens": 90}, "mock")


if llm.PROVIDER == "mock":
    llm.MOCK_HANDLERS.append(_mock)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("alert_id")
    ap.add_argument("--prompt", default="v2")
    ap.add_argument("--model")
    a = ap.parse_args()
    alert = load_alerts()[a.alert_id.upper()]
    print(f"LLM: {llm.describe()} · prompt {a.prompt} · trigger: {alert['trigger']} · {len(alert['transactions'])} transactions")
    out = triage(alert, a.prompt, a.model)
    print(json.dumps({k: v for k, v in out.items() if k != "usage"}, indent=2))
    print(f"\nGolden label: {alert['golden']}")
