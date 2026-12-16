"""Use-case scoring engine (used by the CLI and the Streamlit app).

Priority = Value×wV + Feasibility×wF + (6−Complexity)×wC + (6−Risk)×wR   (all criteria 1–5)
Quadrant: Quick win (high value, high feasibility), Strategic bet (high value, low feasibility),
          Fill-in (low value, high feasibility), Deprioritise.
Quick ROI per use case (first 3 years, simple and transparent — refine in Toolkit 13):
  annual benefit = volume × minutes saved / 60 × €/h × realisation
  3-yr ROI = (3 × benefit − build − 3 × run) ÷ (build + 3 × run);  payback months = build ÷ monthly net
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent


@dataclass
class Weights:
    value: float = 0.45
    feasibility: float = 0.30
    complexity: float = 0.10
    risk: float = 0.15
    # inside the groups
    impact: float = 0.5
    fit: float = 0.25
    users: float = 0.25
    data: float = 0.5
    tech: float = 0.3
    owner: float = 0.2
    high_value: float = 3.5
    high_feasibility: float = 3.5
    realisation: float = 0.6

    def check(self):
        tot = self.value + self.feasibility + self.complexity + self.risk
        if abs(tot - 1) > 0.01:
            raise ValueError(f"group weights must sum to 1.0 (now {tot:.2f})")


def load(path: Path | None = None) -> pd.DataFrame:
    return pd.read_csv(path or HERE / "data" / "use_cases.csv")


def score(df: pd.DataFrame, w: Weights) -> pd.DataFrame:
    w.check()
    d = df.copy()
    d["value_score"] = d.business_impact * w.impact + d.strategic_fit * w.fit + d.user_impact * w.users
    d["feasibility_score"] = d.data * w.data + d.tech_feasibility * w.tech + d.owner * w.owner
    d["priority"] = (d.value_score * w.value + d.feasibility_score * w.feasibility
                     + (6 - d.complexity) * w.complexity + (6 - d.risk) * w.risk).round(2)
    d["quadrant"] = [
        "Quick win" if v >= w.high_value and f >= w.high_feasibility else
        "Strategic bet" if v >= w.high_value else "Fill-in" if f >= w.high_feasibility else "Deprioritise"
        for v, f in zip(d.value_score, d.feasibility_score)]
    d["annual_benefit_eur"] = (d.volume_per_year * d.minutes_saved_per_case / 60 * d.loaded_cost_per_hour * w.realisation).round(0)
    cost3 = d.build_cost_eur + 3 * d.run_cost_per_year_eur
    d["roi_3y"] = ((3 * d.annual_benefit_eur - cost3) / cost3).round(2)
    monthly_net = (d.annual_benefit_eur - d.run_cost_per_year_eur) / 12
    d["payback_months"] = [round(b / m, 1) if m > 0 else None for b, m in zip(d.build_cost_eur, monthly_net)]
    d["rank"] = d.priority.rank(ascending=False, method="min").astype(int)
    return d.sort_values("rank")


COLUMNS = ["rank", "id", "name", "quadrant", "value_score", "feasibility_score", "priority", "annual_benefit_eur", "roi_3y", "payback_months", "depends_on"]
