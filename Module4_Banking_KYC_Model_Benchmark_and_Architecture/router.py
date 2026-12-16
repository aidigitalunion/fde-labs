"""Model routing with validation-based escalation — the cost/quality pattern used in production gateways.

  python router.py --small qwen2.5:3b --large qwen2.5:7b --n 20

Strategy: try the SMALL model first; run deterministic checks (valid JSON, all fields, ISO date, boolean PEP);
escalate to the LARGE model only when a check fails. Compared with sending everything to the large model.
Output: output/routing_report.md
"""
from __future__ import annotations

import argparse
import statistics
from pathlib import Path

import kyc_extract as K

HERE = Path(__file__).parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--small", default="qwen2.5:3b")
    ap.add_argument("--large", default="qwen2.5:7b")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--large-cost", type=float, default=1.0, help="relative cost of one large call (small = 0.2)")
    a = ap.parse_args()
    cases = K.load_cases()[:a.n]
    routed, baseline = [], []
    for c in cases:
        K.use_model_for_mock(a.small)
        out, t1 = K.extract(c["text"], a.small)
        problems = K.validate(out)
        lat, cost, used = t1["latency_ms"], 0.2, "small"
        if problems:
            K.use_model_for_mock(a.large)
            out, t2 = K.extract(c["text"], a.large)
            lat, cost, used = lat + t2["latency_ms"], cost + a.large_cost, "small→large"
        routed.append({"acc": K.score(out, c["gold"])["field_accuracy"], "lat": lat, "cost": cost, "used": used, "why": ",".join(problems)})
        K.use_model_for_mock(a.large)
        ob, tb = K.extract(c["text"], a.large)
        baseline.append({"acc": K.score(ob, c["gold"])["field_accuracy"], "lat": tb["latency_ms"], "cost": a.large_cost})
        print(f"  {c['id']}: {used:<12} {('escalated: ' + routed[-1]['why']) if problems else ''}")
    esc = sum(r["used"] != "small" for r in routed) / len(routed)
    m = lambda rows, k: statistics.mean(r[k] for r in rows)
    md = f"""# Routing experiment — small first, escalate on failed checks

Small model: `{a.small}` · Large model: `{a.large}` · Documents: {len(cases)}

| Strategy | Field accuracy | Avg latency (ms) | Relative cost per doc | Escalation rate |
|---|---|---|---|---|
| Always large | {m(baseline, 'acc'):.1%} | {m(baseline, 'lat'):.0f} | {m(baseline, 'cost'):.2f} | — |
| Small → large on failed checks | {m(routed, 'acc'):.1%} | {m(routed, 'lat'):.0f} | {m(routed, 'cost'):.2f} | {esc:.0%} |

**Questions for your ADR:** Is the accuracy difference acceptable for KYC? Which errors pass the checks undetected
(hint: a wrong but well-formed value)? What check would catch them? What does the cost difference mean at 200,000 documents/year?
"""
    (HERE / "output").mkdir(exist_ok=True)
    (HERE / "output" / "routing_report.md").write_text(md, encoding="utf-8")
    print("\n" + md)


if __name__ == "__main__":
    main()
