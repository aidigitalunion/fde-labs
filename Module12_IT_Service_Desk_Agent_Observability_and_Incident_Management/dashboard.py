"""SLO dashboard + alerting computed from traces (trace-derived metrics).

  python dashboard.py --tag baseline
  python dashboard.py --tag incident --compare baseline

Writes output/dashboard_<tag>.md. Alerts link to runbooks/.
"""
import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

import yaml

H = Path(__file__).parent
RUNBOOK = {"availability": "runbooks/RB01_availability.md", "latency_p95_ms": "runbooks/RB02_latency.md", "tool_error_rate": "runbooks/RB01_availability.md",
           "classification_accuracy": "runbooks/RB03_quality.md", "tokens_per_ticket": "runbooks/RB04_cost.md", "escalation_rate_max": "runbooks/RB03_quality.md"}


def p(xs, q):
    xs = sorted(xs)
    return xs[max(0, math.ceil(q * len(xs)) - 1)] if xs else 0


def slis(tag):
    spans = [json.loads(line) for line in (H / "output" / "spans.jsonl").read_text(encoding="utf-8").splitlines()]
    roots = [s for s in spans if s["name"] == "ticket.handle" and s["attributes"].get("app.run_tag") == tag]
    if not roots:
        raise SystemExit(f"no tickets with run tag '{tag}' — run simulate_traffic.py --tag {tag} first")
    ids = {r["trace_id"] for r in roots}
    kids = [s for s in spans if s["trace_id"] in ids and s["name"] != "ticket.handle"]
    tools = [s for s in kids if s["name"].startswith("tool ")]
    llm = [s for s in kids if s["name"].startswith("chat ")]
    labelled = [r for r in roots if "ticket.category_correct" in r["attributes"]]
    by_step = defaultdict(list)
    for s in kids:
        by_step[s["name"]].append(s)
    tok = sum(s["attributes"].get("gen_ai.usage.input_tokens", 0) + s["attributes"].get("gen_ai.usage.output_tokens", 0) for s in llm)
    return {
        "availability": sum(r["status"] != "ERROR" for r in roots) / len(roots),
        "latency_p95_ms": p([r["duration_ms"] for r in roots], .95),
        "tool_error_rate": sum(s["status"] == "ERROR" for s in tools) / max(1, len(tools)),
        "classification_accuracy": sum(r["attributes"]["ticket.category_correct"] for r in labelled) / max(1, len(labelled)),
        "tokens_per_ticket": tok / len(roots),
        "escalation_rate_max": sum(r["attributes"].get("ticket.escalated", False) for r in roots) / len(roots),
    }, {"tickets": len(roots), "latency_p50_ms": p([r["duration_ms"] for r in roots], .5),
        "steps": {k: (len(v), sum(x["duration_ms"] for x in v) / len(v), sum(x["status"] == "ERROR" for x in v),
                      sum(x["attributes"].get("gen_ai.usage.input_tokens", 0) for x in v) / len(v)) for k, v in sorted(by_step.items())},
        "models": sorted({r["attributes"].get("app.model") for r in roots}), "prompts": sorted({r["attributes"].get("app.prompt_version") for r in roots}),
        "by_category": {c: (sum(1 for r in labelled if r["attributes"].get("ticket.category") == c),
                            sum(r["attributes"]["ticket.category_correct"] for r in labelled if r["attributes"].get("ticket.category") == c))
                        for c in sorted({r["attributes"].get("ticket.category") for r in labelled})}}


def breach(k, v, slo):
    return v > slo if k in ("latency_p95_ms", "tool_error_rate", "tokens_per_ticket", "escalation_rate_max") else v < slo


def fmt(k, v):
    return f"{v:.0f} ms" if "ms" in k else f"{v:.0f}" if k == "tokens_per_ticket" else f"{v:.1%}"


ap = argparse.ArgumentParser()
ap.add_argument("--tag", required=True)
ap.add_argument("--compare")
a = ap.parse_args()
slo = yaml.safe_load((H / "slo.yaml").read_text(encoding="utf-8"))
cur, info = slis(a.tag)
prev = slis(a.compare)[0] if a.compare else None
alerts = [k for k in slo if breach(k, cur[k], slo[k])]
md = [f"# Service-desk agent — SLO dashboard (`{a.tag}`)", "", f"Tickets: {info['tickets']} · model(s): {', '.join(info['models'])} · prompt: {', '.join(info['prompts'])} · p50 latency {info['latency_p50_ms']:.0f} ms", "",
      "| SLI | Value | SLO | Status |" + (f" `{a.compare}` |" if prev else ""), "|---|---|---|---|" + ("---|" if prev else "")]
for k in slo:
    md.append(f"| {k} | {fmt(k, cur[k])} | {('≤ ' if breach(k, 1e12, 0) else '≥ ')}{fmt(k, slo[k])} | {'🔴 BREACH' if k in alerts else '🟢 ok'} |" + (f" {fmt(k, prev[k])} |" if prev else ""))
budget = (1 - cur["availability"]) / (1 - slo["availability"])
md += ["", f"Error budget burn (availability): **{budget:.1f}×** the allowed rate" + (" — fast burn, page on-call" if budget >= 2 else ""), "",
       "## 🚨 Alerts firing", ""] + ([f"- **{k}** = {fmt(k, cur[k])} (SLO {fmt(k, slo[k])}) → runbook `{RUNBOOK[k]}`" for k in alerts] or ["None."])
md += ["", "## Breakdown by step", "", "| Span | Count | Avg ms | Errors | Avg input tokens |", "|---|---|---|---|---|"]
md += [f"| {k} | {n} | {d:.1f} | {e} | {t:.0f} |" for k, (n, d, e, t) in info["steps"].items()]
md += ["", "## Predicted category (count / correct)", "", " · ".join(f"{c}: {n}/{ok}" for c, (n, ok) in info["by_category"].items())]
out = H / "output" / f"dashboard_{a.tag}.md"
out.write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
print(f"\nWritten {out.relative_to(H)}")
