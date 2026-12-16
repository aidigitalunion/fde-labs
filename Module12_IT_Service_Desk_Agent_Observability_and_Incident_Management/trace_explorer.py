"""Explore traces in output/spans.jsonl.

  python trace_explorer.py --last                         # the most recent trace as a tree
  python trace_explorer.py --tag incident --slowest 3     # the 3 slowest tickets of a run (trees)
  python trace_explorer.py --tag incident --errors        # failed tickets with their exceptions
  python trace_explorer.py --trace <trace_id>
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path

H = Path(__file__).parent
spans = [json.loads(line) for line in (H / "output" / "spans.jsonl").read_text(encoding="utf-8").splitlines()]
by_trace = defaultdict(list)
for s in spans:
    by_trace[s["trace_id"]].append(s)
roots = [s for s in spans if s["name"] == "ticket.handle"]

KEYS = ["ticket.id", "ticket.category", "ticket.priority", "ticket.outcome", "gen_ai.request.model", "gen_ai.usage.input_tokens",
        "gen_ai.usage.output_tokens", "tool.attempt", "tool.cache_hit", "app.prompt_version", "ticket.category_correct"]


def show(trace_id):
    ss = sorted(by_trace[trace_id], key=lambda s: s["start"])
    kids = defaultdict(list)
    for s in ss:
        kids[s["parent_id"]].append(s)

    def walk(s, depth):
        attrs = " ".join(f"{k.split('.')[-1]}={s['attributes'][k]}" for k in KEYS if k in s["attributes"])
        flag = " ❌ " + "; ".join(dict.fromkeys(e.get("exception.message", e["name"]) for e in s["events"])) if s["status"] == "ERROR" else ""
        print(f"{'  ' * depth}{'└─ ' if depth else ''}{s['name']:<22} {s['duration_ms']:>8.1f} ms  {attrs}{flag}")
        for k in kids[s["span_id"]]:
            walk(k, depth + 1)
    print(f"\ntrace {trace_id}")
    for r in kids[None]:
        walk(r, 0)


ap = argparse.ArgumentParser()
ap.add_argument("--last", action="store_true")
ap.add_argument("--trace")
ap.add_argument("--tag")
ap.add_argument("--slowest", type=int)
ap.add_argument("--errors", action="store_true")
a = ap.parse_args()
sel = [r for r in roots if a.tag in (None, r["attributes"].get("app.run_tag"))]
if a.trace:
    show(a.trace)
elif a.slowest:
    for r in sorted(sel, key=lambda r: -r["duration_ms"])[: a.slowest]:
        show(r["trace_id"])
elif a.errors:
    errs = [r for r in sel if r["status"] == "ERROR"]
    print(f"{len(errs)} failed tickets")
    for r in errs[:5]:
        show(r["trace_id"])
else:
    show(roots[-1]["trace_id"])
