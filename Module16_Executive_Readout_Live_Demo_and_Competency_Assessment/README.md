# Module 16 Lab: Executive Readout, Live Demo and Competency Assessment

**Industry:** cross-industry (uses your Module 15 capstone) · **Time:** 1 day · **Work in:** capstone teams, then individually · **Cost:** €0

## The scenario

Your capstone team presents the supply-exception agent to a **steering committee** (CFO, CISO, COO, Head of Planning, works council; played by instructors and other teams). You have **10 minutes**: 7 for readout + live demo, 3 for hard questions. The committee decides whether to fund a pilot.

Afterwards, each participant completes the **final competency assessment**: knowledge quiz, self/peer/assessor scoring against the FDE framework, growth since Module 1, and a 90-day development plan.

## What you will achieve

- Build a **decision-oriented executive readout** in which every number is traceable.
- Run a **live demo** with a pre-flight check, roles and a fallback plan.
- Handle **hard executive questions** with direct, evidence-based answers.
- Assess yourself honestly against the **FDE competency framework** and plan your next 90 days.

**Deliverables:** `output/executive_readout.pptx` (polished), the live demo, peer reviews, `output/competency_report_<name>.md` with radar chart, and `templates/development_plan.md`.

## Files

| Path | Purpose |
|---|---|
| `readout/readout_content.yaml` | Your readout text (edit it) |
| `readout/build_readout.py` | Builds a 9-slide PowerPoint with speaker notes from your content + capstone scorecards |
| `demo/preflight.py` | Pre-demo checks → DEMO GO / NO-GO |
| `qa/exec_questions.yaml`, `qa/qa_drill.py` | Executive Q&A practice with scoring and follow-up questions |
| `assessment/competency_framework.yaml` | 10 FDE capabilities (same as Module 1), levels 1–4, evidence per lab |
| `assessment/quiz.yaml`, `assessment/take_quiz.py` | 20-question knowledge check (pass 70 %) |
| `assessment/self_assessment.csv`, `peer_reviews.csv`, `assessor_scores.csv` | Score sheets to fill |
| `assessment/score_assessment.py` | Combines everything → report, radar chart, development plan |
| `data/example_*` | A worked example to run first |
| `templates/` | Demo runbook, peer review form, assessor rubric, development plan |

---

## Part A — Build the readout (60 min)

▶ **Do:** edit `readout/readout_content.yaml` with your team's content. Keep each line short.

💻
```bash
python readout/build_readout.py
```
👀 `Written output/executive_readout.pptx (9 slides, speaker notes included) · scores from ...scorecards.csv`. It reads your Module 15 `output/scorecards.csv` (first run = "first version", best passing run = "current version"). No capstone runs yet? Try `--scores data/sample_scorecards.csv`.

Slides: title · decision ask with 3 key numbers · problem · architecture · evaluation before/after · controls and risks · value · next steps · number trace.

▶ **Do:** open the deck in PowerPoint, LibreOffice Impress or Google Slides and **polish it**: your company template, a screenshot of the control tower on slide 4, your words in the speaker notes. Rules:
1. **Ask first.** The decision is on slide 2, not slide 9.
2. **One message per slide**, written as the title.
3. **Every number traceable:** keep the appendix slide and update it if you add numbers.
4. Show the **first version that failed**: it proves you measure.

## Part B — Prepare and rehearse the live demo (60 min)

💻 30 minutes before the demo (and once now):
```bash
python demo/preflight.py
```
👀 PASS/FAIL per check with a fix, then `DEMO GO ✅`. It resets the capstone data, tests the offline fallback, checks that your LLM answers, times the EX01 demo case, and re-runs the release gates with today's model (this takes a few minutes with a real model).

▶ **Do:** complete `templates/demo_runbook.md` (roles, script, what to say when something breaks). Rehearse **twice** with a timekeeper. Use Module 15 `templates/demo_script.md`.

🧠 **Think:** what is your plan if the model gives a wrong answer *live*? (Hint: turn it into evidence that your gates work.)

## Part C — Executive Q&A drill (45 min)

💻 Run the worked example first:
```bash
python qa/qa_drill.py --answers data/example_qa_answers.yaml
```
👀 The strong CISO answer covers all key points (clarity 4/5); "It goes down." covers nothing (clarity 2/5). Each gets a follow-up question.

💻 Then practise, in pairs, out loud first, then typed:
```bash
python qa/qa_drill.py --n 3 --seconds 90
python qa/qa_drill.py --persona CFO --n 2
```
Answer pattern: **answer in the first sentence → evidence → what you will do to be sure.** Say "I don't know yet; here is how we will find out" when that is the truth.

> Offline, the "executive" scores length and the first sentence only. With a real model (`LLM_PROVIDER=ollama`) it judges meaning and asks sharper follow-ups.

## Part D — Steering committee (10 min per team)

7 minutes readout + demo, 3 minutes Q&A. Other teams fill `templates/peer_review_form.md` and, for each presenter, `assessment/peer_reviews.csv`.

## Part E — Competency assessment (60 min, individual)

💻 1. Run the worked example to see the output:
```bash
python assessment/take_quiz.py --name "Example Student" --answers data/example_student_answers.txt
python assessment/score_assessment.py --name "Example Student" --self data/example_self.csv --peers data/example_peers.csv --assessor data/example_assessor.csv --baseline data/example_module1_baseline.csv --quiz output/quiz_Example_Student.json
```
👀 `Score 18/20 = 90% → PASS`, then a table per capability (Module 1 → self / peers / assessor → **final**, growth, "over-rates self" notes), `Readiness: 🟠 NOT YET` (security and deployment below 2.5), a development plan for the 3 lowest capabilities, and `output/competency_radar_Example_Student.png`.

💻 2. Your own assessment:
```bash
python assessment/take_quiz.py --name "Your Name"
```
Fill `assessment/self_assessment.csv` (level 1–4 + **evidence**: which lab artefact proves it). Collect peer scores in `assessment/peer_reviews.csv`; the assessor fills `assessment/assessor_scores.csv` (rubric: `templates/assessor_rubric.md`).
```bash
python assessment/score_assessment.py --name "Your Name" --quiz "output/quiz_Your_Name.json"
```
By default it compares with your Module 1 file `../Module1_FDE_Role_Decoder_RFP_Analyser/templates/competency_self_assessment.csv` (1–5 scale, converted to 1–4).

▶ **Do:** turn the generated development plan into `templates/development_plan.md`: real actions on a real engagement, with evidence and a mentor.

🧠 **Think:** where you "over-rate yourself", what evidence would change the assessor's mind? Where you "under-rate yourself", what is stopping you from claiming it?

---

## ✅ Self-check

💻 `python check_lab.py` should end with `11/11 checks passed` (it builds the sample deck, runs the pre-flight against the Module 15 reference prompt, the Q&A drill, the quiz and the assessment example).

## Troubleshooting

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: pptx` / `matplotlib` | `pip install -r ../requirements.txt` |
| Deck shows "FAIL" for the current version | No passing capstone run yet: improve the prompt in Module 15 Part C, or use `--scores` with a file of your choice |
| Pre-flight: release gates fail | Expected until your `prompts/system_v2.txt` is improved; or pass `--prompt` with your best prompt file |
| Assessor score missing | The readiness decision needs the assessor sheet; the report still shows self/peer scores |

## How you are assessed

| Criterion | Evidence |
|---|---|
| Executive readout | Decision-first deck, traceable numbers, honest before/after |
| Live demo | Pre-flight GO or a well-executed fallback; storyline kept to time |
| Q&A | Direct answers with evidence; follow-ups handled |
| Self-awareness and growth | Competency report, evidence per capability, concrete 90-day plan |
