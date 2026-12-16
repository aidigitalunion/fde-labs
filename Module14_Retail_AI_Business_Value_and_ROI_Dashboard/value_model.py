"""Measures the AI pilot's effect and turns it into a business case.

  python value_model.py                     # effect estimates (3 methods) + ROI/NPV + sensitivity → output/value_report.md
  python value_model.py --method naive_before_after     # see how a wrong method changes the business case

Methods
  naive_before_after   pilot stores: during − before            (fooled by the season)
  naive_pilot_vs_control  during: pilot − control               (fooled by store selection)
  diff_in_diff         (pilot during − before) − (control during − before)   ← use this, with a bootstrap 90 % interval
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

H = Path(__file__).parent
KPIS = {"lost_sales_eur": "Lost sales (€/store/week)", "waste_eur": "Fresh waste (€/store/week)", "ordering_hours": "Ordering hours (h/store/week)",
        "stockout_rate": "Stock-out rate"}


def load() -> pd.DataFrame:
    return pd.read_csv(H / "data" / "store_weeks.csv")


def store_means(df):
    return df.groupby(["store", "group", "period"])[list(KPIS) + ["llm_tokens"]].mean().reset_index()


def effect(sm: pd.DataFrame, kpi: str, method: str) -> float:
    m = sm.groupby(["group", "period"])[kpi].mean()
    if method == "naive_before_after":
        return m["pilot", "pilot"] - m["pilot", "before"]
    if method == "naive_pilot_vs_control":
        return m["pilot", "pilot"] - m["control", "pilot"]
    return (m["pilot", "pilot"] - m["pilot", "before"]) - (m["control", "pilot"] - m["control", "before"])


def bootstrap(sm, kpi, n=2000, seed=1):
    """Resample stores (the unit that was assigned) with replacement; 90 % interval of the DiD estimate."""
    rng = np.random.default_rng(seed)
    w = sm.pivot_table(index=["store", "group"], columns="period", values=kpi).reset_index()
    d = {g: (w[w.group == g]["pilot"] - w[w.group == g]["before"]).to_numpy() for g in ("pilot", "control")}
    vals = [rng.choice(d["pilot"], len(d["pilot"])).mean() - rng.choice(d["control"], len(d["control"])).mean() for _ in range(n)]
    return np.percentile(vals, 5), np.percentile(vals, 95)


def business_case(eff: dict, tokens_per_store_week: float, a: dict) -> dict:
    f, r, c = a["finance"], a["rollout"], a["costs"]
    wk = r["weeks_per_year"]
    per_store = {"recovered_margin": -eff["lost_sales_eur"] * f["gross_margin"] * wk,
                 "waste_reduction": -eff["waste_eur"] * f["waste_cost_ratio"] * wk,
                 "hours_saved": -eff["ordering_hours"] * f["hourly_cost_eur"] * f["hours_benefit_realisation"] * wk}
    benefit_full = sum(per_store.values()) * r["stores"]
    run_cost = (c["per_year_eur"]["platform_and_hosting"] + c["per_year_eur"]["support_and_model_ops_fte"]
                + c["per_year_eur"]["licence_per_store"] * r["stores"] + tokens_per_store_week * wk * r["stores"] * c["llm_price_per_million_tokens_eur"] / 1e6)
    one_off = sum(c["one_off_eur"].values())
    cash = [-one_off] + [benefit_full * ramp - run_cost for ramp in r["ramp_up"][: f["horizon_years"]]]
    npv = sum(v / (1 + f["discount_rate"]) ** t for t, v in enumerate(cash))
    cum, payback = -one_off, None
    for y, ramp in enumerate(r["ramp_up"][: f["horizon_years"]], 1):
        monthly = (benefit_full * ramp - run_cost) / 12
        for mth in range(1, 13):
            cum += monthly
            if payback is None and cum >= 0:
                payback = (y - 1) * 12 + mth
    total_cost = one_off + run_cost * f["horizon_years"]
    total_benefit = sum(benefit_full * ramp for ramp in r["ramp_up"][: f["horizon_years"]])
    return {"benefit_per_store_year": per_store, "benefit_full_year": benefit_full, "run_cost_year": run_cost, "one_off": one_off,
            "cashflows": cash, "npv": npv, "roi": (total_benefit - total_cost) / total_cost, "payback_months": payback,
            "llm_cost_year": tokens_per_store_week * wk * r["stores"] * c["llm_price_per_million_tokens_eur"] / 1e6}


def sensitivity(eff, tok, a, base_npv):
    """Tornado: NPV when each driver moves −30 % / +30 % (one at a time)."""
    out = []
    drivers = [("effect: lost sales", ("eff", "lost_sales_eur")), ("effect: waste", ("eff", "waste_eur")), ("effect: hours", ("eff", "ordering_hours")),
               ("gross margin", ("finance", "gross_margin")), ("hours realisation", ("finance", "hours_benefit_realisation")),
               ("licence per store", ("costs.per_year_eur", "licence_per_store")), ("rollout stores", ("rollout", "stores"))]
    for name, (sect, key) in drivers:
        res = []
        for mult in (0.7, 1.3):
            e2, a2 = dict(eff), json.loads(json.dumps(a))
            if sect == "eff":
                e2[key] *= mult
            elif sect == "costs.per_year_eur":
                a2["costs"]["per_year_eur"][key] *= mult
            else:
                a2[sect][key] *= mult
            res.append(business_case(e2, tok, a2)["npv"])
        out.append((name, res[0], res[1], max(abs(res[0] - base_npv), abs(res[1] - base_npv))))
    return sorted(out, key=lambda x: -x[3])


def eur(x):
    return f"€{x:,.0f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", default="diff_in_diff", choices=["diff_in_diff", "naive_before_after", "naive_pilot_vs_control"])
    a = ap.parse_args()
    df, A = load(), yaml.safe_load((H / "assumptions.yaml").read_text(encoding="utf-8"))
    sm = store_means(df)
    methods = ["naive_before_after", "naive_pilot_vs_control", "diff_in_diff"]
    table = {k: {m: effect(sm, k, m) for m in methods} for k in KPIS}
    ci = {k: bootstrap(sm, k) for k in KPIS}
    eff = {k: table[k][a.method] for k in KPIS}
    tok = sm[(sm.group == "pilot") & (sm.period == "pilot")].llm_tokens.mean()
    bc = business_case(eff, tok, A)
    tornado = sensitivity(eff, tok, A, bc["npv"])
    case_by_method = {m: business_case({k: table[k][m] for k in KPIS}, tok, A)["npv"] for m in methods}
    md = ["# Value report — AI replenishment pilot, Kempen Fresh (fictional)", "",
          f"Pilot: 12 stores vs 28 control stores, 12 weeks before vs 12 weeks during. Method used for the business case: **{a.method}**.", "",
          "## 1. Measured effect per store per week", "", "| KPI | Naive before/after | Naive pilot vs control | **Diff-in-diff** | DiD 90 % interval |", "|---|---|---|---|---|"]
    for k, label in KPIS.items():
        f = (lambda v: f"{v * 100:+.2f} pts") if k == "stockout_rate" else (lambda v: f"{v:+,.1f}")
        md.append(f"| {label} | {f(table[k]['naive_before_after'])} | {f(table[k]['naive_pilot_vs_control'])} | **{f(table[k]['diff_in_diff'])}** | {f(ci[k][0])} … {f(ci[k][1])} |")
    md += ["", "Negative = improvement (less lost sales, waste, hours, stock-outs).", "",
           "## 2. Business case (rollout to {} stores)".format(A["rollout"]["stores"]), "",
           "| Item | Per year |", "|---|---|",
           *(f"| Benefit per store: {k.replace('_', ' ')} | {eur(v)} |" for k, v in bc["benefit_per_store_year"].items()),
           f"| **Benefit, full year, all stores** | **{eur(bc['benefit_full_year'])}** |",
           f"| Run cost (platform, support, licences, LLM) | {eur(bc['run_cost_year'])} |",
           f"| of which LLM tokens | {eur(bc['llm_cost_year'])} |",
           f"| One-off investment | {eur(bc['one_off'])} |", "",
           f"**NPV ({A['finance']['horizon_years']} y, {A['finance']['discount_rate']:.0%}): {eur(bc['npv'])} · ROI: {bc['roi']:.0%} · payback: {bc['payback_months']} months**", "",
           "Cash flows: " + " · ".join(f"Y{t}: {eur(v)}" for t, v in enumerate(bc["cashflows"])), "",
           "## 3. What the method does to the business case", "", "| Method | NPV |", "|---|---|", *(f"| {m} | {eur(v)} |" for m, v in case_by_method.items()), "",
           "## 4. Sensitivity (NPV with each driver −30 % / +30 %)", "", "| Driver | NPV at −30 % | NPV at +30 % |", "|---|---|---|",
           *(f"| {n} | {eur(lo)} | {eur(hi)} |" for n, lo, hi, _ in tornado), ""]
    (H / "output").mkdir(exist_ok=True)
    (H / "output" / "value_report.md").write_text("\n".join(md), encoding="utf-8")
    (H / "output" / "value_numbers.json").write_text(json.dumps({"method": a.method, "effects": eff, "npv": bc["npv"], "roi": bc["roi"],
                                                                 "payback_months": bc["payback_months"], "benefit_full_year": bc["benefit_full_year"],
                                                                 "run_cost_year": bc["run_cost_year"], "one_off": bc["one_off"],
                                                                 "npv_by_method": case_by_method}, indent=2), encoding="utf-8")
    print("\n".join(md[4:]))


if __name__ == "__main__":
    main()
