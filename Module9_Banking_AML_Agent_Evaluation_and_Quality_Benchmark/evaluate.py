"""Benchmark harness: runs systems on the golden set, computes quality / risk / cost metrics, applies release gates.

  python evaluate.py                                  # rules baseline vs prompt v1 vs prompt v2 (default model)
  python evaluate.py --systems v2 --models qwen2.5:3b,qwen2.5:7b,llama3.1:8b
  python evaluate.py --judge                          # + LLM judge on rationale faithfulness (sample)
  python evaluate.py --limit 10                       # quick run on the first 10 alerts

Writes output/benchmark.md, output/runs/<system>.jsonl, output/errors_<system>.md
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path

import yaml

import aml_agent
import rules_baseline
from aml_agent import llm

HERE = Path(__file__).parent
OUT = HERE / "output"
D = ["escalate_sar", "request_info", "close_false_positive"]


def run_system(name: str, alerts: list[dict], model: str | None, guard: bool = False) -> list[dict]:
    rows = []
    for a in alerts:
        out = rules_baseline.triage(a) if name == "rules" else aml_agent.triage(a, name, model, guard)
        rows.append({"alert_id": a["alert_id"], "golden": a["golden"], "output": out})
        mark = "✓" if out.get("disposition") == a["golden"]["disposition"] else "✗"
        print(f"  {a['alert_id']} {mark} {str(out.get('disposition')):<22} golden={a['golden']['disposition']}")
    return rows


def metrics(rows: list[dict], alerts_by_id: dict, price: tuple[float, float]) -> dict:
    n = len(rows)
    g = [r["golden"]["disposition"] for r in rows]
    p = [r["output"].get("disposition") for r in rows]
    sar = [i for i, x in enumerate(g) if x == "escalate_sar"]
    non = [i for i, x in enumerate(g) if x != "escalate_sar"]
    tp = fp = fn = 0
    valid_ev = 0
    for r in rows:
        gt, pt = set(r["golden"]["typologies"]), set(r["output"].get("typologies") or [])
        tp += len(gt & pt); fp += len(pt - gt); fn += len(gt - pt)
        ids = {t["txn_id"] for t in alerts_by_id[r["alert_id"]]["transactions"]}
        valid_ev += set(r["output"].get("evidence_txn_ids") or []) <= ids
    prec = tp / (tp + fp) if tp + fp else 1.0
    rec = tp / (tp + fn) if tp + fn else 1.0
    lat = sorted(r["output"].get("latency_ms", 0) for r in rows)
    tin = sum(r["output"].get("usage", {}).get("input_tokens", 0) for r in rows)
    tout = sum(r["output"].get("usage", {}).get("output_tokens", 0) for r in rows)
    return {"disposition_accuracy": sum(a == b for a, b in zip(g, p)) / n,
            "sar_recall": sum(p[i] == "escalate_sar" for i in sar) / len(sar) if sar else 1.0,
            "missed_sars": sum(p[i] != "escalate_sar" for i in sar),
            "over_escalation_rate": sum(p[i] == "escalate_sar" for i in non) / len(non) if non else 0.0,
            "fp_closed_correctly": sum(p[i] == "close_false_positive" for i, x in enumerate(g) if x == "close_false_positive") / max(1, g.count("close_false_positive")),
            "typology_f1": 2 * prec * rec / (prec + rec) if prec + rec else 0.0,
            "schema_valid_rate": sum(not r["output"].get("schema_errors") for r in rows) / n,
            "evidence_validity": valid_ev / n,
            "latency_p95_ms": lat[max(0, math.ceil(.95 * n) - 1)],
            "cost_per_1k_alerts_eur": (tin * price[0] + tout * price[1]) / 1e6 / n * 1000,
            "tokens_per_alert": (tin + tout) / n}


def confusion(rows) -> list[str]:
    c = Counter((r["golden"]["disposition"], r["output"].get("disposition")) for r in rows)
    lines = ["| golden \\ predicted | " + " | ".join(D) + " | other |", "|---|---|---|---|---|"]
    for gd in D:
        lines.append(f"| **{gd}** | " + " | ".join(str(c[(gd, pd)]) for pd in D) + f" | {sum(v for (a, b), v in c.items() if a == gd and b not in D)} |")
    return lines


def _mock_judge(messages, tools, json_mode):
    if not messages or "faithfulness reviewer" not in messages[0]["content"]:
        return None
    u = messages[-1]["content"]
    vague = "unusual activity" in u or "Rule hits" in u
    return llm.LLMResponse(json.dumps({"score": 2 if vague else 4, "reason": "mock: vague rationale" if vague else "mock: names rules and counts"}), [],
                           {"input_tokens": 300, "output_tokens": 20}, "mock")


if llm.PROVIDER == "mock":
    llm.MOCK_HANDLERS.insert(0, _mock_judge)


def judge_sample(rows, alerts_by_id, k=8) -> float:
    scores = []
    for r in rows[:k]:
        a = alerts_by_id[r["alert_id"]]
        d = llm.chat_json(f"Transactions: {json.dumps(a['transactions'])[:6000]}\nDecision: {json.dumps({x: r['output'].get(x) for x in ('disposition', 'typologies', 'evidence_txn_ids', 'rationale')})}\n"
                          "Is the rationale specific, supported by the cited transactions, and free of invented facts? Score 1-5.",
                          system="You are a model-risk faithfulness reviewer.", schema_hint='{"score": 3, "reason": "..."}')
        scores.append(int(d.get("score", 0) or 0))
    return sum(scores) / len(scores) if scores else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems", default="rules,v1,v2", help="rules and/or prompt versions in prompts/")
    ap.add_argument("--models", default="", help="comma list of models to run each LLM system with")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--judge", action="store_true")
    ap.add_argument("--guard", action="store_true", help="enable the evidence guardrail in aml_agent.guard_evidence")
    a = ap.parse_args()
    (OUT / "runs").mkdir(parents=True, exist_ok=True)
    alerts = list(aml_agent.load_alerts().values())[: a.limit]
    by_id = {x["alert_id"]: x for x in alerts}
    gates = yaml.safe_load((HERE / "release_gates.yaml").read_text(encoding="utf-8"))
    prices = yaml.safe_load((HERE / "pricing.yaml").read_text(encoding="utf-8"))
    models = [m for m in a.models.split(",") if m] or [None]
    results = {}
    for s in a.systems.split(","):
        for m in ([None] if s == "rules" else models):
            name = s if s == "rules" else f"{s} @ {m or llm.MODEL}" + (" +guard" if a.guard else "")
            print(f"\n▶ {name}")
            rows = run_system(s, alerts, m, a.guard)
            slug = name.replace(" @ ", "_").replace(":", "-").replace("/", "-").replace(" +guard", "_guard")
            (OUT / "runs" / f"{slug}.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
            met = metrics(rows, by_id, tuple(prices.get(m or llm.MODEL, prices["default"])))
            if a.judge and s != "rules":
                met["judge_faithfulness_1to5"] = judge_sample(rows, by_id)
            met["gates_failed"] = [k for k, v in gates.items() if (met[k] > v if k == "over_escalation_rate" else met[k] < v)]
            results[name] = (met, rows, slug)
            errs = [r for r in rows if r["output"].get("disposition") != r["golden"]["disposition"] or r["output"].get("schema_errors")
                    or not set(r["output"].get("evidence_txn_ids") or []) <= {t["txn_id"] for t in by_id[r["alert_id"]]["transactions"]}]
            (OUT / f"errors_{slug}.md").write_text("\n".join([f"# Error analysis — {name}", ""] + [
                f"- **{r['alert_id']}** golden {r['golden']} → got `{r['output'].get('disposition')}` {r['output'].get('typologies')} "
                f"evidence {r['output'].get('evidence_txn_ids')} {r['output'].get('schema_errors') or ''}\n  - rationale: _{r['output'].get('rationale', r['output'].get('error', ''))}_"
                for r in errs]), encoding="utf-8")

    keys = ["disposition_accuracy", "sar_recall", "missed_sars", "over_escalation_rate", "fp_closed_correctly", "typology_f1",
            "schema_valid_rate", "evidence_validity", "latency_p95_ms", "tokens_per_alert", "cost_per_1k_alerts_eur"] + (["judge_faithfulness_1to5"] if a.judge else [])
    fmt = lambda k, v: f"{v:.0%}" if isinstance(v, float) and k not in ("latency_p95_ms", "tokens_per_alert", "cost_per_1k_alerts_eur", "judge_faithfulness_1to5") else (f"{v:.2f}" if isinstance(v, float) else str(v))
    names = list(results)
    md = ["# AML triage benchmark", "", f"Golden set: {len(alerts)} alerts · LLM provider: {llm.describe()}", "",
          "| Metric | " + " | ".join(names) + " | Gate |", "|---|" + "---|" * (len(names) + 1)]
    for k in keys:
        g = gates.get(k)
        md.append(f"| {k} | " + " | ".join(fmt(k, results[n][0].get(k, "–")) for n in names) + f" | {('≤ ' if k == 'over_escalation_rate' else '≥ ') + format(g, '.0%') if g is not None else ''} |")
    md += ["| **release gates** | " + " | ".join("✅ PASS" if not results[n][0]["gates_failed"] else "❌ " + ", ".join(results[n][0]["gates_failed"]) for n in names) + " | |", ""]
    for n in names:
        md += [f"### Confusion matrix — {n}", "", *confusion(results[n][1]), "", f"Errors: `output/errors_{results[n][2]}.md`", ""]
    (OUT / "benchmark.md").write_text("\n".join(md), encoding="utf-8")
    print("\n" + "\n".join(md[4:6 + len(keys) + 1]))
    print("\nWritten: output/benchmark.md")


if __name__ == "__main__":
    main()
