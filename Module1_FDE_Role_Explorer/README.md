# Module 1 Lab: FDE Role Explorer

**Industry:** Cross-industry · **Time:** 110 minutes · **Work in:** pairs · **Cost:** €0 (local model, or no model at all)

## The scenario

You have just joined an AI company as a **Forward Deployed Engineer (FDE)**. Next Monday you start at your first customer, the (fictional) City of Meerhoven. Before you go, your manager wants to be sure you understand the job:

1. *"Can you explain what an FDE is, and what it is not?"*
2. *"Do you know what you own across the whole delivery, from discovery to adoption?"*
3. *"Do you know your own gaps, and how you will handle them on this customer?"*

This lab answers those three questions.

## What you will learn

By the end of this lab you will be able to:

- **Explain** where the FDE role comes from and why it matters now that most AI pilots stall.
- **Tell apart** the FDE from the solutions engineer, consultant, data scientist, customer success and product team.
- **Describe** the capabilities employers ask for, using five real-style job descriptions.
- **Assess** your own level on 10 FDE capabilities, with evidence, and name your top-3 gaps.
- **Map** what the FDE owns, shares and supports in each of the seven delivery stages.
- **Write** a one-page FDE mission brief for a real customer situation.

**Deliverables:** your **competency matrix** (`output/competency_matrix.md`) and your **mission brief** (`my_work/mission_brief.md`), plus your lifecycle map.

## Before you start

- You have completed `../00_LAB_SETUP.md` and `python ../check_setup.py` passes.
- Open a terminal in this folder with `.venv` activated.
- No model? Set `LLM_PROVIDER=mock`. Only Step 4 and the optional coach in Step 7 use a model.

| File | What it is |
|---|---|
| `role_quiz.py` | Step 2: ten questions on the origin and purpose of the role, each one explained |
| `sort_roles.py` | Step 3: scores your role sort and explains every difference |
| `role_decoder.py` | Steps 4–5: decodes job descriptions and builds your competency matrix |
| `lifecycle_map.py` | Step 6: compares your responsibility map with a reference |
| `review_brief.py` | Step 7: checks your mission brief against a rubric, with an optional AI coach |
| `my_work/` | **Your** files. Each script creates its file here the first time you run it |
| `data/` | Job descriptions, activity cards, the customer situation and worked examples |

---

## Part A: Understand the role (35 min)

### Step 1: Write your own definition first (5 min)

🎯 **Goal:** capture what you believe today, so you can see what changes by the end of the lab.

▶ **Do:** create `my_work/my_definition.md` and write two sentences: *"An FDE is … . An FDE is different from a consultant because … ."*

✅ **Outcome:** your baseline definition. You will come back to it in Step 8.

### Step 2: Where the role comes from and why it matters now (10 min)

🎯 **Goal:** know the origin of the role, why AI made it essential, and how an FDE is measured.

💻
```bash
python role_quiz.py
```

▶ **Do:** answer the ten questions (A, B, C or D). Read every explanation, also when you were right.

👀 After each answer you see *Correct* or *Not quite*, plus the reason. At the end: your score and `output/quiz_result.md`.

✅ **Outcome:** you can explain in one minute where the FDE came from (Palantir's embedded engineers), why it matters now (pilots stall on data, integration, ownership, governance and adoption, not on the model), and that an FDE is measured by **what runs in production**.

🧠 **Think:** which answer surprised you? Discuss it with your partner.

### Step 3: FDE or not? Sort 24 activities (20 min)

🎯 **Goal:** draw the boundary between the FDE and the roles around it.

💻
```bash
python sort_roles.py
```

👀 The first run creates `my_work/role_sort.csv` and stops.

▶ **Do:** open `my_work/role_sort.csv` (Excel or VS Code). For each of the 24 activities, fill in `my_role` with one of: **FDE, Solutions engineer, Consultant, Data scientist, Customer success, Product team**. Decide as a pair. Save the file, then run the command again.

👀 Your score, and for every activity where you differ from the reference: your answer, the reference and **why**. The report is in `output/role_sort_report.md`, with all FDE activities listed together.

✅ **Outcome:** you can state the pattern: *the FDE works after the deal, inside the customer's environment, and stays accountable until the solution runs, is used, creates value and can be handed over.*

🧠 **Think:** the most debated cards are usually A14 (feeding gaps back to the product team) and A21 (presenting the value achieved). Why does the reference give them to the FDE?

---

## Part B: Know the competencies and your gaps (30 min)

### Step 4: Decode five job descriptions (10 min)

🎯 **Goal:** see which capabilities employers really ask for, and how AI can help you read documents faster.

💻
```bash
python role_decoder.py extract
```

👀 Each job description is rated, then a table of 10 capabilities × 5 job descriptions (scores 1–5) with an average, saved to `output/role_matrix.md`. With `qwen2.5:7b` this takes 1–3 minutes.

▶ **Do:** open `data/fde_job_descriptions.md` and check **two** ratings against the text. Do you agree with the model?

✅ **Outcome:** you know which capabilities appear in every FDE job description, and you have checked a model's output against its source, the first habit of the course.

### Step 5: Assess yourself and build your competency matrix (20 min)

🎯 **Goal:** an honest, evidence-based view of your strengths and gaps.

💻
```bash
python role_decoder.py gaps
```

👀 The first run creates `my_work/my_scores.csv` and stops.

▶ **Do:** fill in `self_score_1_to_5` and one piece of **evidence** for each capability (a project, a situation, a certificate). Use this scale, then run the command again.

| Score | Meaning |
|---|---|
| 1 | Never done it |
| 2 | Done it with help |
| 3 | Done it on my own |
| 4 | Done it under customer pressure |
| 5 | I teach others |

👀 `output/competency_matrix.md`: market demand, your score, the gap with a bar, your evidence, your two strengths and your top-3 priorities. Scores of 3 or more without evidence are flagged.

▶ **Do:** complete the action, the evidence you will create, and the date for each of your top-3 priorities.

✅ **Outcome:** **deliverable 1, your competency matrix.** Your partner challenges one score: *"What is your evidence?"*

---

## Part C: Own the outcome across the lifecycle (20 min)

### Step 6: Map what the FDE owns in each delivery stage (20 min)

🎯 **Goal:** understand what "owning the outcome end to end" means in practice, stage by stage.

💻
```bash
python lifecycle_map.py
```

👀 The first run creates `my_work/lifecycle_map.csv` and stops.

▶ **Do:** for each of the 14 activities across the seven stages (Discover, Scope, Design, Build, Validate, Deploy, Operate and adopt), set `fde_involvement` to **Owns, Shares, Supports** or **Not involved**. Add who else is involved. Save and run again.

👀 A table with ✔ or ✖ per activity, the stages where you own nothing, whether you under-claimed or over-claimed, and an explanation for every difference. Saved to `output/lifecycle_report.md`.

✅ **Outcome:** you can explain that the FDE is the only role that owns something in **every** stage, and also what the FDE does **not** own: acceptance sign-off, permit decisions, the product roadmap.

🧠 **Think:** new FDEs often stop owning things after Build. What goes wrong for the customer when nobody owns Deploy, adoption and handover?

---

## Part D: Apply it to your first customer (25 min)

### Step 7: Write your mission brief for Meerhoven (20 min)

🎯 **Goal:** turn your understanding of the role into a concrete plan for a real situation.

▶ **Do:** read `data/customer_situation.md` (one page). Then run:

💻
```bash
python review_brief.py
```

👀 The first run creates `my_work/mission_brief.md` from the template and stops.

▶ **Do:** fill in all seven sections. Use your lifecycle map (what you own) and your competency matrix (your gaps). Then run the review again. Add `--coach` for three improvement points from the AI coach:

💻
```bash
python review_brief.py --coach
```

👀 An 11-point rubric with ✔ or ✖, for example *outcome is measurable*, *says what you do not own*, *names the works council*, *handles the chatbot promise from sales*, plus the coach's advice, in `output/brief_review.md`.

▶ **Do:** improve the ✖ items. Then swap briefs with your partner: *"As the sponsor, would I sign this? What would I ask first?"*

✅ **Outcome:** **deliverable 2, your FDE mission brief.** Stuck? Compare it with the worked example in `data/example_mission_brief.md`, but only after your own attempt.

### Step 8: Look back (5 min)

▶ **Do:** reopen `my_work/my_definition.md` from Step 1. Rewrite your definition in two sentences.

✅ **Outcome:** you can see what you learned. Share the biggest change with the group.

---

## ✅ Self-check (instructors and fast finishers)

💻
```bash
python check_lab.py
```

👀 `14/14 checks passed — lab works end to end.` (It uses the worked examples in `data/`, so it never touches your own files.)

## Troubleshooting

| Problem | Fix |
|---|---|
| A script says "Created my_work/… from the template" and stops | That is intended: fill in the file, save it, run the command again |
| `… is still empty` | You ran the script before filling in the file, or the file is still open in Excel without being saved |
| `Run Step 4 first` | Run `python role_decoder.py extract` before `gaps` |
| `Cannot reach http://localhost:11434` | Start Ollama, or set `LLM_PROVIDER=mock` |
| `model did not return valid JSON` in Step 4 | Use `qwen2.5:7b` (`LLM_MODEL=qwen2.5:7b`); small or "thinking" models sometimes break JSON |
| Excel saves the CSV with semicolons | Use *Save As → CSV UTF-8 (comma delimited)*, or edit the file in VS Code |

## 🚀 Stretch goals

1. Add a job description you found online to `data/fde_job_descriptions.md` (as `## JD-F · …`) and run Step 4 again. Does the demand profile change?
2. Add two activity cards of your own to `data/activity_cards.csv` that your group disagreed on, with a reference role and a reason.
3. Run Step 4 with two models (`LLM_MODEL=llama3.1:8b`) and compare the ratings. Where do they disagree?

## How you are assessed

| Criterion | Evidence |
|---|---|
| Can explain the role, its origin and how it is measured | Quiz score 8/10 or better; your rewritten definition |
| Knows the boundaries with adjacent roles | Role sort report and your reasons for the cards you debated |
| Honest, evidence-based self-assessment | Competency matrix with evidence and a dated 90-day plan |
| Understands end-to-end ownership | Lifecycle map with no ownership gaps, and correct "not owned" items |
| Can apply it to a customer | Mission brief scoring 9/11 or more, and the partner's sponsor question answered |

## What comes next

Your competency matrix comes back in **Module 16**, where you measure how far you have grown. Your mission brief is the starting point for **Module 2, customer discovery**, where you find the customer's real problem with evidence.
