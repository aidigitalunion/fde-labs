# Module 3 Lab: Insurance AI Use-Case Scorer and Transformation Roadmap

**Industry:** Insurance · **Time:** 90 minutes · **Work in:** teams of 3 (sponsor, FDE, finance) · **Cost:** €0

## The scenario

**VerzekerPlus** (fictional insurer) has **12 AI ideas** from different departments, but the budget is **€900k one-off + €250k per year** and the AI team has 6 engineers. The Chief Operating Officer asks: *"Which one first, what is the plan for the year, and can you prove it pays back?"*

## What you will achieve

- Score a portfolio with **transparent, weighted criteria**, and see how the weights change the answer.
- Classify use cases into quick wins, strategic bets, fill-ins and deprioritise.
- Compute a **first ROI and payback** per use case. Numbers come from code, never from the LLM.
- Check a portfolio against **budget, run cost and dependencies**.
- Produce an MVP business case and a **12-month roadmap in three waves**.

**Deliverables:** `output/ranked_use_cases.csv` (with your agreed weights) and `output/business_case.md` (edited by your team).

## Files

| File | Purpose |
|---|---|
| `data/use_cases.csv` | 12 use cases with scores (1–5), volumes, time saved, costs, dependencies |
| `data/insurer_profile.md` | Strategy, KPIs, constraints, risk appetite |
| `scoring.py` | The scoring and ROI formulas. Read the comment at the top |
| `scorer_cli.py` | Command-line ranking |
| `app.py` | Interactive Streamlit app (sliders, editable table, chart, budget check) |
| `business_case.py` | Business case and roadmap: Python computes the numbers, the LLM writes the narrative |

> The Excel versions of these tools are in the Toolkit folder (`03`, `04`, `13`). You can use them instead of the app.

---

## Step 1: Understand the customer (5 min)

▶ **Do:** read `data/insurer_profile.md`. As a team, write down the 3 KPIs the COO cares about and the 2 constraints that rule out some ideas.

## Step 2: Read the formulas (5 min)

▶ **Do:** open `scoring.py` and read the docstring. Answer these:
- Why are complexity and risk **inverted** (6 − score)?
- What does the **realisation factor** do, and why is 0.6 used rather than 1.0?

## Step 3: Get a first ranking (5 min)

💻
```bash
python scorer_cli.py
```

👀 A table of 12 use cases sorted by priority, with quadrant, annual benefit, 3-year ROI and payback months.

✅ **Checkpoint:** which use case is ranked #1? Which has the highest ROI? Are they the same?

🧠 **Think:** "Meeting notes & actions" has a spectacular ROI. Why is it still not the right MVP for this COO?

## Step 4: Agree the weights like a real steering committee (15 min)

💻
```bash
streamlit run app.py
```

👀 Your browser opens at `http://localhost:8501`.

▶ **Do:** role-play the discussion:
- **Sponsor (COO):** "Value matters most, claim cycle time is our KPI."
- **Finance:** "Risk and payback matter."
- **FDE:** "Feasibility decides whether we can deliver in 4 months."

Agree weights that total 100% and write down **why**. Watch the ranking and chart change as you move the sliders.

✅ **Checkpoint:** record your final weights and the resulting top 3.

## Step 5: Challenge the scores (10 min)

▶ **Do:** in the editable table, change at least **two scores** you disagree with, using evidence from the profile. For example:
- underwriting systems are **batch-only**, so feasibility for UC05 should be lower
- **no customer-facing AI before an internal pilot** lowers UC09

🧠 **Think:** how sensitive is the ranking? If one score change moves the #1, your recommendation needs more evidence.

## Step 6: Build a portfolio that fits the budget (10 min)

▶ **Do:** in section 4 of the app, select the use cases you propose for 2027. Watch build cost, run cost and **missing dependencies**. For example, UC03 depends on UC01, and UC04 depends on UC02.

✅ **Checkpoint:** your portfolio is within €900k build and €250k run per year, and has no missing dependencies.

▶ **Do:** click **Download ranking (CSV)** and save it as `output/ranked_use_cases.csv`, or run `python scorer_cli.py` with your weights, for example:

```bash
python scorer_cli.py --value 0.4 --feasibility 0.35 --complexity 0.1 --risk 0.15
```

## Step 7: Draft the business case and roadmap (10 min)

💻 (use your own choices)
```bash
python business_case.py --mvp UC02 --wave2 UC01,UC04 --wave3 UC03
```

👀 `output/business_case.md` contains a metrics table (computed), a narrative (written by the LLM), a three-wave roadmap and a budget check.

## Step 8: Review the AI narrative (10 min)

▶ **Do:** read the narrative critically.
- Does it use **only** the computed numbers? Delete any number that is not in the metrics table.
- Does it respect the **risk appetite**: no automated payment or underwriting decisions?
- Rewrite the **Ask** so it requests a decision: budget, team, data access, and a date.

🧠 **Think:** why do we compute numbers in code and let the LLM only write words? *(LLMs are unreliable at arithmetic, and executives will check your numbers.)*

## Step 9: Present (10 min)

▶ **Do:** each team gets 3 minutes with the "COO" (instructor): MVP → why it beats the alternatives → value and payback → roadmap → the decision you need.

---

## ✅ Self-check

💻 `python check_lab.py` should end with `9/9 checks passed`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `streamlit: command not found` | Activate `.venv`; or run `python -m streamlit run app.py` |
| "Group weights must add up to 100%" | Adjust the sliders until Total = 100% |
| `Run python scorer_cli.py first` | `business_case.py` needs `output/ranked_use_cases.csv` |
| Port 8501 in use | `streamlit run app.py --server.port 8502` |

## 🚀 Stretch goals

1. Add a **"regulatory exposure"** criterion (EU AI Act / DORA) to `use_cases.csv` and `scoring.py`.
2. Add a **sensitivity table** to the app: rank #1 under ±20% of each weight.
3. Model the MVP in **Toolkit 13 (ROI Calculator)** with three scenarios and compare it with the quick ROI here.

## How you are assessed

| Criterion | Evidence |
|---|---|
| Transparent prioritisation | Weights agreed with a written rationale; score changes justified |
| Financial realism | Realisation factor used; budget, run cost and dependencies checked |
| Executive quality | Business case uses computed numbers only; a clear decision is asked |
| Roadmap logic | Waves respect dependencies and risk appetite |
