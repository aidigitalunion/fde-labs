"""Process mining with pandas — discover how complaints REALLY flow, from the event log.

  python process_mining.py                       # whole log
  python process_mining.py --category "billing dispute"

Outputs: output/process_report.md, output/process_map.mmd (paste into https://mermaid.live or view in VS Code)
Optional: pip install pm4py  ->  python process_mining.py --pm4py   (adds a BPMN/heuristics view; note pm4py is AGPL-licensed)
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
OUT = HERE / "output"


def load(category: str | None) -> pd.DataFrame:
    df = pd.read_csv(HERE / "data" / "ticket_events.csv", parse_dates=["timestamp"])
    if category:
        df = df[df["category"] == category]
    return df.sort_values(["case_id", "timestamp"]).reset_index(drop=True)


def analyse(df: pd.DataFrame) -> dict:
    cases = df.groupby("case_id")
    dur = (cases["timestamp"].max() - cases["timestamp"].min()).dt.total_seconds() / 3600
    variants = cases["activity"].agg(lambda s: " → ".join(s)).value_counts()
    df = df.copy()
    df["next_activity"] = cases["activity"].shift(-1)
    df["wait_h"] = (cases["timestamp"].shift(-1) - df["timestamp"]).dt.total_seconds() / 3600
    edges = df.dropna(subset=["next_activity"]).groupby(["activity", "next_activity"]).agg(
        count=("case_id", "size"), avg_wait_h=("wait_h", "mean")).reset_index().sort_values("count", ascending=False)
    waits = df.dropna(subset=["next_activity"]).groupby("next_activity")["wait_h"].agg(["mean", "median", "count"]).sort_values("mean", ascending=False)
    has = lambda act: cases["activity"].apply(lambda s: act in set(s))
    per_case = pd.DataFrame({
        "duration_h": dur,
        "transferred": has("Transfer to other team"),
        "customer_called_again": has("Customer calls again"),
        "reopened": has("Reopen ticket"),
        "needed_approval": has("Supervisor approval"),
        "category": cases["category"].first(),
    })
    return {"df": df, "dur": dur, "variants": variants, "edges": edges, "waits": waits, "per_case": per_case}


def report(r: dict, title: str) -> str:
    pc, dur = r["per_case"], r["dur"]
    L = [f"# Process mining report — {title}", "",
         f"- Cases: **{len(pc)}** · Events: **{len(r['df'])}** · Distinct variants: **{len(r['variants'])}**",
         f"- Case duration: median **{dur.median():.0f} h**, mean {dur.mean():.0f} h, 90th percentile {dur.quantile(.9):.0f} h",
         f"- Transferred at least once: **{pc.transferred.mean():.0%}** · Customer called again: **{pc.customer_called_again.mean():.0%}** · "
         f"Reopened: **{pc.reopened.mean():.0%}** · Needed supervisor approval: **{pc.needed_approval.mean():.0%}**", "",
         "## Where cases wait (average hours BEFORE each activity starts)", "", "| Activity | Avg wait (h) | Median (h) | Occurrences |", "|---|---|---|---|"]
    for act, row in r["waits"].head(8).iterrows():
        L.append(f"| {act} | {row['mean']:.1f} | {row['median']:.1f} | {int(row['count'])} |")
    L += ["", "## Impact of rework on duration (median hours)", "", "| Pattern | With | Without |", "|---|---|---|"]
    for col, name in [("transferred", "Transfer between teams"), ("customer_called_again", "Customer calls again"), ("needed_approval", "Supervisor approval")]:
        L.append(f"| {name} | {dur[pc[col]].median():.0f} | {dur[~pc[col]].median():.0f} |")
    L += ["", "## By category", "", "| Category | Cases | Median duration (h) | Transfer rate |", "|---|---|---|---|"]
    for cat, g in pc.groupby("category"):
        L.append(f"| {cat} | {len(g)} | {g.duration_h.median():.0f} | {g.transferred.mean():.0%} |")
    L += ["", "## Top 5 variants (paths)", ""]
    for v, n in r["variants"].head(5).items():
        L.append(f"- **{n}** cases: {v}")
    return "\n".join(L)


def mermaid(edges: pd.DataFrame, min_count: int = 15) -> str:
    ids, lines = {}, ["flowchart LR"]
    nid = lambda a: ids.setdefault(a, f"A{len(ids)}")
    for _, e in edges[edges["count"] >= min_count].iterrows():
        lines.append(f'  {nid(e.activity)}["{e.activity}"] -->|"{int(e["count"])} · {e.avg_wait_h:.0f}h"| {nid(e.next_activity)}["{e.next_activity}"]')
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--category")
    ap.add_argument("--pm4py", action="store_true")
    a = ap.parse_args()
    df = load(a.category)
    r = analyse(df)
    OUT.mkdir(exist_ok=True)
    text = report(r, a.category or "all complaints")
    (OUT / "process_report.md").write_text(text, encoding="utf-8")
    (OUT / "process_map.mmd").write_text(mermaid(r["edges"]), encoding="utf-8")
    r["per_case"].to_csv(OUT / "case_metrics.csv")
    print(text + "\n\nWritten: output/process_report.md, output/process_map.mmd, output/case_metrics.csv")
    if a.pm4py:
        import pm4py
        log = pm4py.format_dataframe(df, case_id="case_id", activity_key="activity", timestamp_key="timestamp")
        net = pm4py.discover_heuristics_net(log)
        pm4py.save_vis_heuristics_net(net, str(OUT / "heuristics_net.png"))
        print("pm4py: output/heuristics_net.png")


if __name__ == "__main__":
    main()
