"""Benchmark several models on the KYC extraction task — quality, latency and cost per document.

  python benchmark.py                          # all models in models.yaml (first 20 cases)
  python benchmark.py --models qwen2.5:7b --n 40
  python benchmark.py --report                 # rebuild the scorecard from all previous runs

Outputs: output/benchmark_runs.csv (one row per model × case, appended) and output/model_scorecard.md
"""
from __future__ import annotations

import argparse
import csv
import statistics
from pathlib import Path

import yaml

import kyc_extract as K

HERE = Path(__file__).parent
OUT = HERE / "output"
RUNS = OUT / "benchmark_runs.csv"
COLS = ["provider", "model", "case_id", "valid_json", "field_accuracy", "exact_match", "pep_correct", "latency_ms",
        "input_tokens", "output_tokens", "cost_eur", "wrong_fields"]


def run(models: list[dict], n: int):
    cases = K.load_cases()[:n]
    OUT.mkdir(exist_ok=True)
    new = not RUNS.exists()
    with open(RUNS, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        if new:
            w.writeheader()
        for m in models:
            K.use_model_for_mock(m["name"])
            print(f"\n== {m['name']} ({K.llm.PROVIDER}) on {len(cases)} documents")
            for i, c in enumerate(cases, 1):
                try:
                    out, tele = K.extract(c["text"], m["name"])
                except K.llm.LLMError as e:
                    print(f"   ! {e}"); break
                s = K.score(out, c["gold"])
                cost = (tele["input_tokens"] * m.get("price_in", 0) + tele["output_tokens"] * m.get("price_out", 0)) / 1e6
                w.writerow({"provider": K.llm.PROVIDER, "model": m["name"], "case_id": c["id"], "valid_json": out is not None,
                            "field_accuracy": round(s["field_accuracy"], 3), "exact_match": s["exact_match"], "pep_correct": s["pep_correct"],
                            **tele, "cost_eur": round(cost, 6), "wrong_fields": ";".join(s.get("wrong_fields", []))})
                print(f"   {i:>2}/{len(cases)} {c['id']}  acc={s['field_accuracy']:.0%}  {tele['latency_ms']:.0f} ms", flush=True)


def report():
    rows = list(csv.DictReader(open(RUNS, encoding="utf-8")))
    by = {}
    for r in rows:
        by.setdefault((r["provider"], r["model"]), []).append(r)
    L = ["# KYC extraction — model scorecard", "",
         "| Provider | Model | Docs | Valid JSON | Field accuracy | Exact match | PEP correct | p50 latency | p95 latency | Cost / 1,000 docs | Most-missed fields |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    summary = []
    for (prov, model), rs in by.items():
        lat = sorted(float(r["latency_ms"]) for r in rs)
        p95 = lat[max(int(len(lat) * .95) - 1, 0)]
        acc = statistics.mean(float(r["field_accuracy"]) for r in rs)
        miss = {}
        for r in rs:
            for f in filter(None, r["wrong_fields"].split(";")):
                miss[f] = miss.get(f, 0) + 1
        top = ", ".join(f"{k} ({v})" for k, v in sorted(miss.items(), key=lambda kv: -kv[1])[:3]) or "—"
        pct = lambda col: sum(r[col] == "True" for r in rs) / len(rs)
        cost = statistics.mean(float(r["cost_eur"]) for r in rs) * 1000
        L.append(f"| {prov} | {model} | {len(rs)} | {pct('valid_json'):.0%} | {acc:.1%} | {pct('exact_match'):.0%} | {pct('pep_correct'):.0%} | "
                 f"{statistics.median(lat):.0f} ms | {p95:.0f} ms | €{cost:.2f} | {top} |")
        summary.append((model, acc, p95, cost))
    L += ["", "## Your decision", "", "- Quality threshold agreed with the bank: field accuracy ≥ 95%, PEP correct = 100%",
          "- Recommended model / routing: …", "- Why (quality, latency, cost, residency, licence): …"]
    (OUT / "model_scorecard.md").write_text("\n".join(L), encoding="utf-8")
    print("\n" + "\n".join(L[:4 + len(by)]) + "\n\nWritten: output/model_scorecard.md")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", help="comma-separated model names (default: all in models.yaml)")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(HERE / "models.yaml", encoding="utf-8"))["models"]
    if not a.report:
        chosen = [m for m in cfg if not a.models or m["name"] in a.models.split(",")] or [{"name": x, "price_in": 0, "price_out": 0} for x in a.models.split(",")]
        run(chosen, a.n)
    report()
