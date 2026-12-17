# Module 2 Lab: Telecom AI Discovery Assistant

**Industry:** Telecom · **Time:** 90 minutes · **Work in:** pairs · **Cost:** €0

## The scenario

**TeleNova** (fictional) is losing customers because complaints take too long to resolve. The Head of Customer Care asks your FDE team: *"Where should AI help — and how do you know?"*

You get two kinds of evidence:
- An **event log** of 800 complaint cases (6,877 events) exported from their CRM.
- **Four interview transcripts**: the Head of Customer Care, a billing agent, a team lead and the IT architect.

Your job is to find the real bottlenecks with **data** and **voices**, then propose three AI opportunities grounded in evidence.

## What you will achieve

- Run **process mining** on a real-style event log with open-source Python (pandas). Find waiting times, rework loops and transfer rates.
- Draw the **as-is process map** automatically (Mermaid).
- Use an LLM to extract **structured, quantified pain points** with verbatim quotes, and check the quotes.
- **Triangulate**: where do the interview claims match the data, and where do they not?
- Produce three AI opportunities in Opportunity Canvas format (Toolkit 02), each backed by evidence.

**Deliverables:** `output/process_report.md`, `output/process_map.mmd`, a reviewed `output/pain_points.csv`, a completed `templates/triangulation.md`, and an edited `output/opportunities.md`.

## Files

| File | Purpose |
|---|---|
| `data/ticket_events.csv` | Event log: case_id, activity, timestamp, resource, channel, category |
| `data/interviews/*.md` | Four synthetic interview transcripts |
| `process_mining.py` | Durations, variants, waiting times, rework, transfers, process map |
| `interview_extractor.py` | LLM: transcripts → structured pain points (JSON/CSV) |
| `opportunity_synthesis.py` | LLM: numbers + pains → three opportunities |
| `templates/triangulation.md` | Your claims-vs-data table |

---

## Part A: What does the data say? (30 min)

### Step 1: Look at the raw data (5 min)

▶ **Do:** open `data/ticket_events.csv` in VS Code or Excel. Find case `C0001` and read its events in order.

🧠 **Think:** an event log needs three columns for process mining. Which are they? *(case ID, activity, timestamp)*

### Step 2: Mine the process (10 min)

💻
```bash
python process_mining.py
```

👀 A report with:
- the number of cases and variants
- median case duration
- transfer, call-back and reopen rates
- the activities where cases **wait** longest
- the impact of rework on duration, by category

✅ **Checkpoint:** write the numbers down:

| Metric | Value |
|---|---|
| Median case duration (h) | |
| % transferred at least once | |
| Longest wait before which activity? | |
| Median duration with vs without transfer | |

### Step 3: See the map (5 min)

▶ **Do:** open `output/process_map.mmd` and copy its contents into **https://mermaid.live** (or use the VS Code Mermaid preview extension). Each arrow shows *count · average hours waited*.

🧠 **Think:** find the loop "Transfer to other team → Classify complaint". What does it cost?

### Step 4: Drill into billing (10 min)

💻
```bash
python process_mining.py --category "billing dispute"
```

▶ **Do:** compare billing disputes with the whole log. What share of billing cases need supervisor approval, and how much longer do they take? Then run the whole log again (`python process_mining.py`) so the full report is used in Part C.

🚀 **Stretch (optional):** `pip install pm4py`, then `python process_mining.py --pm4py` for a heuristics-net picture. Note that pm4py is AGPL-licensed; check before using it commercially.

---

## Part B: What do people say? (25 min)

### Step 5: Read one interview yourself (5 min)

▶ **Do:** read `data/interviews/02_billing_agent.md` and list its pain points by hand.

### Step 6: Extract pain points with the LLM (5 min)

💻
```bash
python interview_extractor.py
```

👀 A line per interview with the number of pain points found, then `output/pain_points.csv`.

### Step 7: Verify quotes and numbers (10 min)

▶ **Do:** open `output/pain_points.csv` in Excel. For the billing agent interview, check:
- Is every **quote** really in the transcript, word for word? (Use Ctrl+F.)
- Is every **number** copied correctly?
- Did the model miss any of the pain points you found by hand in Step 5?

Fix the CSV by hand. **Your reviewed CSV is the deliverable, not the raw output.**

🧠 **Think:** why do FDEs insist on verbatim quotes? *(Because they make findings credible to the customer and are easy to check.)*

### Step 8: Triangulate (5 min)

▶ **Do:** complete `templates/triangulation.md`. For each interview claim, find the matching number in the process report:

| Claim (interview) | Data says | Match? |
|---|---|---|
| "a third of tickets are classified wrong and bounce between teams" | Transfer rate = ? | ✔ / ✖ |
| "approval waits a day, sometimes two" | Avg wait before Supervisor approval = ? h | |
| "a simple credit can take a week" | Billing median duration = ? h | |

---

## Part C: From evidence to opportunities (25 min)

### Step 9: Generate candidate opportunities (5 min)

💻
```bash
python opportunity_synthesis.py
```

👀 `output/opportunities.md` with three opportunities. Each has a problem, an AI pattern, evidence, value, data, human-in-the-loop, risks and a first experiment.

### Step 10: Challenge and edit (15 min)

▶ **Do:** edit `output/opportunities.md` like a senior FDE:
- Delete any claim that has no number or quote behind it.
- Check that it respects the architect's constraints: **no automatic credits**, EU tenant, internal gateway.
- Is a "not AI" option hiding in the evidence? For example, reducing 48 categories to 10 is a **process fix**.
- Make each first experiment measurable in 2 weeks.

### Step 11: Pitch (5 min)

▶ **Do:** pitch your best opportunity to another pair in 90 seconds: problem (number) → solution → evidence → first experiment.

---

## ✅ Self-check

💻 `python check_lab.py` should end with `10/10 checks passed`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `FileNotFoundError: output/process_report.md` | Run `process_mining.py` before `opportunity_synthesis.py` |
| Few or zero pain points | Use a stronger model (`LLM_MODEL=qwen2.5:7b`) or rerun; small models can be lazy |
| Mermaid diagram too busy | Change `min_count` in `mermaid()` to 30 |

## 🚀 Stretch goals

1. Add a column `customer_effort` to the process mining output (number of customer touches per case).
2. Find which **channel** has the highest transfer rate.
3. Change `PROMPT` in `interview_extractor.py` so the output also includes `stakeholder_concerns` (unions, control over money).
4. **Analyse a customer document with an LLM.** In `stretch_rfp_analyser/`, run `python rfp_analyser.py` on the City of Meerhoven RFP. Fact-check every extracted item against the source, list the hidden needs the RFP does not write down, and improve the prompt with `--prompt`.

## How you are assessed

| Criterion | Evidence |
|---|---|
| Correct process insights | Numbers in your checkpoint table match the report |
| Critical review of AI extraction | Corrections made to `pain_points.csv` |
| Triangulation | At least 3 claims checked against data |
| Evidence-based opportunities | Every claim traceable; constraints respected; one measurable experiment |
