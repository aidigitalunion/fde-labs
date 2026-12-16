"""Drafts the MVP business case and a 12-month roadmap from your ranking.

  python business_case.py --mvp UC02 --wave2 UC01,UC04 --wave3 UC03

The NUMBERS are computed in Python (never by the LLM). The LLM only writes the narrative around them.
Output: output/business_case.md
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.llm import chat, describe  # noqa: E402

HERE = Path(__file__).parent

PROMPT = """You are an FDE writing a one-page business case for an insurer's executive committee.
Write in plain business English, maximum 250 words, sections: Problem, Proposed solution, Value, Risks & controls, Ask.
Use ONLY the numbers in the facts below — do not compute or invent new numbers.
Respect the customer's risk appetite and constraints.

CUSTOMER PROFILE:
{profile}

FACTS FOR THE MVP (computed, authoritative):
{facts}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mvp", default=None, help="use-case id; default = rank 1")
    ap.add_argument("--wave2", default="")
    ap.add_argument("--wave3", default="")
    a = ap.parse_args()
    rpath = HERE / "output" / "ranked_use_cases.csv"
    if not rpath.exists():
        sys.exit("Run python scorer_cli.py first.")
    r = pd.read_csv(rpath)
    mvp = r[r.id == a.mvp].iloc[0] if a.mvp else r.iloc[0]
    facts = {k: (v if not isinstance(v, float) else round(v, 2)) for k, v in mvp.items() if pd.notna(v)}
    print(f"LLM: {describe()}\nMVP: {mvp.id} {mvp['name']}")
    narrative = chat([{"role": "user", "content": PROMPT.format(
        profile=(HERE / "data" / "insurer_profile.md").read_text(encoding="utf-8"), facts=json.dumps(facts, indent=2, default=str))}],
        temperature=0.2).text

    def wave(ids):
        rows = r[r.id.isin([i.strip() for i in ids.split(",") if i.strip()])]
        return rows, "\n".join(f"| {x.id} | {x['name']} | {x.quadrant} | €{x.build_cost_eur:,.0f} | €{x.annual_benefit_eur:,.0f} |" for _, x in rows.iterrows())

    w2, t2 = wave(a.wave2)
    w3, t3 = wave(a.wave3)
    total_build = mvp.build_cost_eur + w2.build_cost_eur.sum() + w3.build_cost_eur.sum()
    md = f"""# Business case & roadmap — VerzekerPlus AI portfolio 2027

## MVP: {mvp.id} · {mvp['name']}

| Metric | Value (computed) |
|---|---|
| Quadrant / rank | {mvp.quadrant} / #{int(mvp['rank'])} |
| Annual benefit (realisation applied) | €{mvp.annual_benefit_eur:,.0f} |
| Build cost / run cost per year | €{mvp.build_cost_eur:,.0f} / €{mvp.run_cost_per_year_eur:,.0f} |
| 3-year ROI | {mvp.roi_3y:.0%} |
| Payback | {mvp.payback_months} months |

{narrative}

## 12-month roadmap

| Wave | Months | Use cases | Goal |
|---|---|---|---|
| 1 — Prove | 1–4 | {mvp.id} | MVP live for one team; quality and value evidence |
| 2 — Extend | 4–8 | {', '.join(w2.id) or '—'} | Reuse platform components; scale to more teams |
| 3 — Transform | 8–12 | {', '.join(w3.id) or '—'} | Higher-value, higher-risk use cases with proven controls |

### Waves 2 and 3

| ID | Use case | Quadrant | Build | Annual benefit |
|---|---|---|---|---|
{t2}
{t3}

**Total build cost in roadmap:** €{total_build:,.0f} (budget €900,000) — {'within' if total_build <= 900000 else 'OVER'} budget.

_Numbers computed by scoring.py; narrative drafted by {describe()} and reviewed by the FDE team._
"""
    (HERE / "output" / "business_case.md").write_text(md, encoding="utf-8")
    print(md[:1500] + "\n...\nWritten: output/business_case.md")


if __name__ == "__main__":
    main()
