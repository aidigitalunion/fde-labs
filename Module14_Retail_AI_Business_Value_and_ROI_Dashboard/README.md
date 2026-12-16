# Module 14 Lab: Retail AI Business Value and ROI Dashboard

**Industry:** Retail · **Time:** 120 minutes · **Work in:** pairs · **Cost:** €0

> ⚠️ "Kempen Fresh", its stores and all figures are **synthetic**. Financial outputs are training examples, not investment advice.

## The scenario

**Kempen Fresh** (fictional, 120 supermarkets) ran a 12-week pilot of an AI replenishment assistant in 12 stores: it proposes daily orders for fresh products and explains them to the store team. The vendor's slide says *"−1.5 points stock-outs, 3× ROI"*. The operations director wants to roll out to all stores.

The CFO asks you: *"What did the pilot really deliver, what is it worth at scale, what does it cost, and how sure are we?"*

## What you will achieve

- See how **naive measurement** misleads: before/after (seasonality) and pilot-vs-control (selection bias).
- Measure the real effect with **difference-in-differences** and a **bootstrap confidence interval**.
- Turn effects into money: **benefit tree**, hard vs soft benefits, full **cost of ownership** (including LLM tokens), **NPV, ROI, payback**.
- Show **sensitivity** (tornado) and build an interactive **Streamlit ROI dashboard**.
- Let an LLM write the executive summary, and **fact-check its numbers in code**.

**Deliverables:** `output/value_report.md`, a dashboard demo, `templates/cfo_one_pager.md`, and `templates/benefits_realisation_plan.md`.

## Files

| File | Purpose |
|---|---|
| `data/generate_pilot.py` | 40 stores × 24 weeks (`data/store_weeks.csv`); read its docstring **after** Step 2 |
| `assumptions.yaml` | Finance, rollout and cost assumptions (each needs an owner) |
| `value_model.py` | Effects (3 methods), bootstrap interval, business case, sensitivity → `output/value_report.md` |
| `dashboard.py` | Streamlit ROI dashboard with assumption sliders |
| `exec_summary.py` | LLM-written summary + number fact-check |
| `templates/` | KPI tree, benefits realisation plan, CFO one-pager |

---

## Step 1: Look at the data like a sceptic (15 min)

💻
```bash
python data/generate_pilot.py
python -c "import pandas as pd; d=pd.read_csv('data/store_weeks.csv'); print(d.groupby(['group','period'])[['sales_eur','stockout_rate','waste_eur','ordering_hours']].mean().round(3))"
```

▶ **Do:** answer from the table only:
1. Were the pilot stores comparable with the control stores **before** the pilot?
2. What happened to the **control** stores between the two periods? Why might that be?

## Step 2: Three ways to measure, one right answer (20 min)

💻
```bash
python value_model.py
```

👀 Section 1 of the output:

| KPI | Naive before/after | Naive pilot vs control | **Diff-in-diff** |
|---|---|---|---|
| Lost sales €/store/week | +66 | −1,029 | **−600** |
| Fresh waste €/store/week | −168 | −286 | **−291** |
| Ordering hours | −1.4 | −4.3 | **−2.9** |
| Stock-out rate | −0.16 pts | −1.45 pts | **−0.51 pts** |

▶ **Do:** explain each column in one sentence:
- **Before/after** on pilot stores mixes the AI effect with the **busy season** (lost sales even go *up*).
- **Pilot vs control** mixes the AI effect with **which stores were chosen** (the best-run ones).
- **Diff-in-diff** subtracts the control stores' change, removing both, assuming both groups would have moved in parallel without the AI.

Now read the docstring of `data/generate_pilot.py`: the true effects were planted. Which method found them?

💻 Look at the trends yourself:
```bash
streamlit run dashboard.py
```
Choose KPI `stockout_rate`: the lines are apart *before* week 12 (selection), both rise after week 12 (season), and the gap widens (AI effect).

🧠 **Think:** the "parallel trends" assumption. How would you check it? (Look at the weeks before the pilot: were both lines moving in parallel?)

## Step 3: From effect to euros (20 min)

▶ **Do:** read `business_case()` in `value_model.py` and `assumptions.yaml`. In section 2 of `output/value_report.md`:

👀 Benefit ≈ €3.2 M/year at full run-rate; run cost ≈ €1.8 M/year (LLM tokens only ≈ €1.6 k!); one-off €1.2 M; **NPV ≈ €1.0 M, ROI 22%, payback 24 months**.

🧠 **Think:**
1. Why is the hours benefit multiplied by `hours_benefit_realisation: 0.5`? When is saved time a **hard** benefit?
2. The LLM cost is tiny. What dominates the cost, and who should negotiate it?
3. Section 3: with the vendor's style of measurement (pilot vs control), NPV is €2.9 M. With before/after it is **negative**. What decision would each have led to?

## Step 4: How sure are we? (15 min)

▶ **Do:** read section 4 (sensitivity). Which two drivers can turn NPV negative at −30%?

💻 Play with the dashboard sidebar:
- Set the **haircut** to 20% (prudence). Is the case still positive?
- Find the **licence price per store** at which NPV = 0. That is your negotiation walk-away price.
- Reduce **stores in rollout** to 60. What happens, and why? (Fixed costs.)

## Step 5: AI-written summary, human-checked numbers (15 min)

💻
```bash
python exec_summary.py
```

👀 A 5-sentence draft, then:
```
Fact-check: ❌ numbers NOT in the value model: 25,000 — fix before sending.
```
The model "helpfully" estimated yearly hours. Is it right? Compute it (2.9 h × 52 weeks × 120 stores). Even if close, **a number nobody can trace is not allowed in a CFO paper**: either add it to `approved_numbers()` with its formula, or remove it.

With a real model, run it 2–3 times: do invented numbers appear?

## Step 6: Recommendation (20 min)

▶ **Do:**
1. Complete `templates/kpi_tree.md` with the numbers.
2. Complete `templates/benefits_realisation_plan.md`. Key design: roll out in **waves** so not-yet-live stores stay a control group, with a **stage gate** after wave 1 on the lower bound of the waste-effect interval.
3. Complete `templates/cfo_one_pager.md`.

📣 **3-minute pitch** to the "CFO" (instructor): decision, number, why we trust it, biggest risk, conditions.

---

## ✅ Self-check

💻 `python check_lab.py` should end with `9/9 checks passed`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Dashboard numbers differ from the report | The sidebar changes assumptions; reset by reloading the page |
| `value_numbers.json was computed with 'naive_...'` | Re-run `python value_model.py` (default method) before `exec_summary.py` |
| Want different numbers | Change the planted effects in `data/generate_pilot.py`, regenerate, and see if DiD still finds them |

## 🚀 Stretch goals

1. **Regression DiD:** `pip install statsmodels` and estimate `kpi ~ treated*post + C(store) + C(week)` with clustered standard errors; compare with the 2×2 DiD.
2. **Parallel-trends test:** run a "placebo" DiD on weeks 1–6 vs 7–12 (no AI yet). It should be ≈ 0.
3. **Monte Carlo NPV:** draw effects from the bootstrap distribution and assumptions from ranges; report P(NPV < 0).

## How you are assessed

| Criterion | Evidence |
|---|---|
| Causal measurement | Explains why naive methods fail and DiD works, with the numbers |
| Financial rigour | Complete cost of ownership, hard vs soft benefits, NPV/ROI/payback |
| Uncertainty | Interval, sensitivity, walk-away licence price |
| Executive communication | Fact-checked summary, one-pager, stage-gated recommendation |
