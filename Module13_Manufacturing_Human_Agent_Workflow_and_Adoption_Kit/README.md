# Module 13 Lab: Manufacturing Human-Agent Workflow and Adoption Kit

**Industry:** Manufacturing · **Time:** 120 minutes · **Work in:** pairs · **Cost:** €0

> ⚠️ "Kempen Plastics", its machines, users and usage data are **synthetic**. Safety rules here are training examples, not a substitute for your site's EHS procedures.

## The scenario

**Kempen Plastics** (fictional) runs 4 injection-moulding lines in 3 shifts. Eight weeks ago it introduced an AI agent that drafts maintenance work orders from machine alarms and operator notes. Technicians and shift leads review the drafts.

The plant manager is unhappy: *"IT says it works. But I hear the night shift doesn't use it, line 3 complains, and nobody can tell me if we save time. And I want to be sure it never releases a safety job on its own."*

You (the FDE) must: **design the human-agent workflow properly**, **prove where adoption works and where not**, and **bring an adoption plan** that fixes both the people side and the product side.

## What you will achieve

- Design **autonomy levels** (L0–L3) per task type, and enforce them **in code**, with a deterministic **safety override**.
- Build a **human-in-the-loop review step** (CLI + Streamlit) with mandatory safety confirmation and **reject reasons as a feedback loop**.
- Analyse 8 weeks of usage with **DuckDB SQL**: adoption funnel, acceptance, rejections by line, time saved, champions and laggards, survey sentiment.
- Find the **root causes** of low adoption (people *and* product), and write a **RACI** and an **ADKAR adoption plan**.

**Deliverables:** `templates/raci_and_autonomy.md`, `templates/adoption_plan.md`, one new SQL query of your own, and a 3-minute pitch to the plant manager.

## Files

| File | Purpose |
|---|---|
| `workflow.yaml` | Autonomy rules (first match wins) and safety keywords |
| `agent_drafter.py` | LLM drafts a work order; code routes it (`route()`) to an autonomy level and reviewer |
| `review.py`, `review_app.py` | Human decisions: approve / edit / reject (with reason); safety confirmation |
| `data/alarms.csv` | 6 alarms to draft |
| `data/generate_usage.py` | 8 weeks of usage (1,222 work orders) + a pulse survey |
| `sql/01…07_*.sql` | Adoption queries |
| `adoption_analytics.py` | Runs all queries with DuckDB → `output/adoption_report.md` |
| `templates/` | RACI & autonomy map, ADKAR adoption plan, shift briefing |

---

## Step 1: Autonomy levels (15 min)

▶ **Do:** read `workflow.yaml`.

| Level | Meaning |
|---|---|
| L0 | Manual, no agent |
| L1 | Agent advises, **human decides** |
| L2 | Agent drafts, **human approves** before release |
| L3 | Agent releases, humans **audit a sample** |

🧠 **Think:** why is the rule *order* important? What would happen if "routine preventive tasks" came before the safety rule, and a preventive job involved a hydraulic hose?

## Step 2: Draft and route (15 min)

💻
```bash
python data/generate_usage.py
python agent_drafter.py
```

👀 Six work orders:
```
WO-1001  P2  L1_human_decides   → shift_lead  [safety-critical ...] ⚠️ safety override: ['burn']
WO-1003  P2  L1_human_decides   → shift_lead  [safety-critical ...] ⚠️ safety override: ['hydraulic leak', 'oil on floor']
WO-1004  P3  L3_auto_with_audit → maintenance_planner [routine preventive tasks] status=released
WO-1005  P1  L2_human_approves  → shift_lead  [production stop]
...
```

▶ **Do:** `python agent_drafter.py --alarm A1003` and look at `safety_related` in the JSON: the **model** said `false`. The **code** override caught it. Now look at WO-1001: the word "burnt" (burnt plastic edges) triggered a safety override. Is that a problem? (A false positive costs a few minutes of a shift lead's time; a false negative could cost a hand. Discuss.)

▶ **Do:** look at the `asset_id` of WO-1005 (`--alarm A1005`). The alarm is on `CNV-31`. Remember this for Step 5.

## Step 3: Human review (15 min)

💻
```bash
python review.py list
python review.py decide WO-1003 approve --by E07                    # refused: safety confirmation missing
python review.py decide WO-1003 approve --by E07 --safety-checked   # ok
python review.py decide WO-1005 reject --by E07                     # refused: a reason is required
python review.py decide WO-1005 reject --by E07 --reason "wrong machine/asset"
streamlit run review_app.py
```

👀 In the app: safety items open with a warning and need the **LOTO checkbox**; you can edit asset, problem, actions and parts before releasing; rejects need a reason.

🧠 **Think:** why force a reject *reason* from a fixed list instead of free text? (You can count them, see Step 5.) What would make a technician at the machine actually use this screen? (Tablet? Dutch language? 2 clicks?)

## Step 4: Adoption analytics with DuckDB (25 min)

💻
```bash
python adoption_analytics.py
```

👀 `✓` for 7 queries and `output/adoption_report.md`. Open it and answer:

| Question | Query | Your answer |
|---|---|---|
| Is adoption growing? What happened in week 4? | 01 | |
| Which shift lags behind, and by how much? | 02 | |
| Which line rejects the most drafts, and why? | 03 | |
| How many hours did assisted work orders save? Why do rejected drafts cost time? | 04 | |
| Who could be a champion on each shift? | 05 | |
| What does the night shift say? | 06 | |
| Was any safety job handled above L1? | 07 | |

👀 Expected: night shift ~40% adoption vs ~85–90% on early/late; line **L3** rejects ~41% with top reason **"wrong machine/asset"**; adoption from 50% (week 1) to ~80% (week 8); no safety work order above L1.

💻 Ask your own question (ad hoc or interactive):
```bash
python adoption_analytics.py --sql "SELECT shift, role, round(avg(minutes_spent),1) AS avg_min FROM wo GROUP BY ALL ORDER BY 1,2"
python adoption_analytics.py --shell
```

▶ **Do:** write **one new query** as `sql/08_<name>.sql` (for example: does adoption differ between technicians and shift leads? Do edited drafts cluster on certain lines? Did night-shift users who attended training adopt more? Hint: join `wo` and `survey` on `user_id`). Re-run `adoption_analytics.py`.

## Step 5: Root causes (15 min)

Connect the dots between the data, the survey and what you saw in Step 2:

| Symptom | Evidence | Root cause | People fix or product fix? |
|---|---|---|---|
| Line 3 rejects drafts | 03 + WO-1005 asset id | | |
| Night shift does not adopt | 02 + 06 | | |
| Week-4 jump on early/late only | 01 + 06 (training) | | |

🧠 **Think:** if you only ran training sessions, which problem would remain? If you only fixed the asset mapping, which one?

## Step 6: RACI and adoption plan (15 min)

▶ **Do:** complete `templates/raci_and_autonomy.md` (decide when a task type may move up a level, with a measurable condition) and `templates/adoption_plan.md` (ADKAR actions per stage, champions per shift, product fixes, KPIs).

📣 **Pitch** (3 min) to the "plant manager": where it works, where it doesn't and why, what you will do, and how you will know it worked.

---

## ✅ Self-check

💻 `python check_lab.py` should end with `16/16 checks passed`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `already released` / `already rejected` | Re-draft: `python agent_drafter.py` (overwrites the queue entries) |
| Review app shows nothing | Role filter: choose `all` in the sidebar, or draft first |
| DuckDB `Binder Error` | Column names are in `data/work_orders.csv` (header line); `GROUP BY ALL` needs DuckDB ≥ 0.8 |
| Real model: drafts in English | Add "Write in Dutch" to `PROMPT` and see if the night-shift comment changes your plan |

## 🚀 Stretch goals

1. **Dashboard:** build a Streamlit page that runs the SQL files and charts adoption per shift per week (`st.line_chart`).
2. **Earn autonomy:** write a query that lists task types/lines where rejection < 5% for the last 4 weeks: candidates to move from L2 to L3. Would you do it for line L3?
3. **SLA escalation:** add a job that flags pending L1/L2 items older than `sla_minutes` and "notifies" the next level (print or e-mail via a local SMTP like MailHog).

## How you are assessed

| Criterion | Evidence |
|---|---|
| Workflow design | Autonomy levels justified; safety enforced in code |
| Data-driven insight | Correct answers to Step 4 + an original query |
| Root-cause thinking | People and product causes separated, with evidence |
| Change leadership | RACI, ADKAR plan with measurable KPIs, convincing pitch |
