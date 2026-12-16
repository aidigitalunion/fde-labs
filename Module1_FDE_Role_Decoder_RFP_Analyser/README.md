# Module 1 Lab: FDE Role Decoder and Public-Sector RFP Analyser

**Industry:** Public sector · **Time:** 75 minutes · **Work in:** pairs · **Cost:** €0 (local model)

## The scenario

The (fictional) City of Meerhoven has published a request for proposal (RFP) for an AI-assisted citizen services platform. Your company wants to bid, and you are the Forward Deployed Engineer who will work on site if you win. Before anyone writes a proposal, your manager asks two questions:

1. *"What does this customer really need, including what they did not write down?"*
2. *"Are you the right FDE for this, and what do you need to learn?"*

## What you will achieve

By the end of this lab you will be able to:

- Use a local open-source LLM to turn a 10-section PDF into a structured needs analysis.
- Tell explicit requirements apart from **hidden needs** (change management, the works council, data quality).
- Spot where the model is wrong, and improve the prompt with evidence.
- Map real FDE job descriptions to 10 capabilities and produce your personal **gap report**.

**Deliverables:** `output/rfp_brief.md` (reviewed and corrected), `templates/customer_needs_vs_fde_response.md` (filled in), `output/my_gap_report.md`.

## Before you start

- You have completed `../00_LAB_SETUP.md` and `python ../check_setup.py` passes.
- Open this folder in VS Code and a terminal with `.venv` activated.

| File | What it is |
|---|---|
| `data/rfp_meerhoven_citizen_services.pdf` | The customer's RFP (synthetic) |
| `data/fde_job_descriptions.md` | Three synthetic FDE job descriptions |
| `rfp_analyser.py` | Reads the PDF, splits it into sections, extracts structured needs with the LLM |
| `role_decoder.py` | Rates the job descriptions against 10 FDE capabilities and computes your gaps |
| `templates/` | Your self-assessment and the response template |

---

## Part A: Analyse the RFP (35 min)

### Step 1: Read like a human first (5 min)

▶ **Do:** open `data/rfp_meerhoven_citizen_services.md` and skim it for 5 minutes. On paper, write down:
- the 3 numbers that matter most to this customer
- the people who could **block** the project
- one need the city did **not** write down

🧠 **Think:** why read it yourself before using AI? (Answer: you need a baseline to judge the model's output.)

### Step 2: Run the analyser (5 min)

💻
```bash
python rfp_analyser.py
```

👀 You should see `analysing section 1/…` for each section, then `Written: output/rfp_analysis.json and output/rfp_brief.md`. On a laptop with `qwen2.5:7b` this takes 1–3 minutes.

✅ **Checkpoint:** `output/rfp_brief.md` exists and has 7 headings.

### Step 3: Fact-check the model (10 min)

▶ **Do:** open `output/rfp_brief.md` next to the source document and mark every line:
- ✔ correct and in the text
- ✖ wrong or invented
- ➕ important item that is missing

Count them in this table:

| | ✔ correct | ✖ wrong/invented | ➕ missing |
|---|---|---|---|
| Your count | | | |

🧠 **Think:** did the model catch these?
- the EU data residency requirement
- that humans must take benefit and permit decisions
- the works council consultation
- the €180,000 cap
- the 16-week pilot

These are the facts that decide whether you win, and whether you can deliver.

### Step 4: Improve the prompt (10 min)

▶ **Do:** copy the `PROMPT` text from `rfp_analyser.py` into a new file `prompts/my_prompt.txt` (create the folder). Improve it. Ideas:
- Ask for a **source quote** next to every item.
- Add a checklist the model must cover: budget, timeline, data residency, human oversight, accessibility, integration, stakeholders who can block.
- Ask it to say "not found" rather than guess.

Keep `{section}` in your prompt, then run:

💻
```bash
python rfp_analyser.py --prompt prompts/my_prompt.txt
```

✅ **Checkpoint:** repeat the count from Step 3. Did ✖ go down and ✔ go up? Record before and after; this is your first evaluation.

### Step 5: Write the customer response (5 min)

▶ **Do:** fill in `templates/customer_needs_vs_fde_response.md` using your corrected analysis. Keep it to one page.

---

## Part B: Decode the FDE role (30 min)

### Step 6: Rate the job descriptions (5 min)

💻
```bash
python role_decoder.py extract
```

👀 A table with 10 capabilities × 3 job descriptions (scores 1–5), plus an average. It is saved to `output/role_matrix.md`.

🧠 **Think:** which capabilities appear in **all three** job descriptions? Which ones surprise you?

### Step 7: Assess yourself honestly (10 min)

▶ **Do:** copy `templates/competency_self_assessment.csv` to `my_scores.csv`. Fill in `self_score_1_to_5` and one piece of **evidence** for each capability (a project, a certificate, a situation).

| Score | Meaning |
|---|---|
| 1 | Never done it |
| 2 | Done it with help |
| 3 | Done it on my own |
| 4 | Done it under customer pressure |
| 5 | I teach others |

### Step 8: Compute your gaps (5 min)

💻
```bash
python role_decoder.py gaps --me my_scores.csv
```

👀 A table sorted by gap with bars, and your top-3 development priorities.

▶ **Do:** complete the actions and dates for your top 3 in `output/my_gap_report.md`.

### Step 9: Pair debrief (10 min)

▶ **Do:** present your top 3 gaps to your partner in 2 minutes. Your partner challenges one score: "What is your evidence?"

---

## ✅ Self-check (instructors and fast finishers)

💻
```bash
python check_lab.py
```

This runs the whole lab offline with the mock model and should end with `9/9 checks passed`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Cannot reach http://localhost:11434` | Start Ollama, or set `LLM_PROVIDER=mock` to test the flow |
| `model did not return valid JSON` | Use a bigger model (`qwen2.5:7b`) or set `LLM_MODEL`; small models sometimes break JSON |
| The analysis is very short | The section is too long for a small model; lower `max_chars` in `split_sections()` to 1500 |
| Text from the PDF looks garbled | Use the `.md` version: `python rfp_analyser.py --file data/rfp_meerhoven_citizen_services.md` |

## 🚀 Stretch goals

1. Run the analysis with two different models (`LLM_MODEL=llama3.1:8b`) and compare their ✔/✖ counts.
2. Add a `"compliance_requirements"` field to `SCHEMA` (GDPR, the EU AI Act transparency duty, the algorithm register).
3. Try a real public tender from your country (public documents only).

## How you are assessed

| Criterion | Evidence |
|---|---|
| Critical review of AI output | Your ✔/✖/➕ counts, before and after |
| Hidden needs identified | At least 3 inferred needs with a rationale |
| Quality of the customer response | Clear, one page, tied to the customer's numbers |
| Honest self-assessment | Evidence column filled; top 3 with dated actions |
