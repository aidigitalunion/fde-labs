# Module 9 Lab: Banking AML Agent Evaluation and Quality Benchmark

**Industry:** Banking · **Time:** 120 minutes · **Work in:** pairs · **Cost:** €0

> ⚠️ Customers, transactions and countries ("Zembla", "Freedonia", "Elbonia") are **fictional**. The typology guide is a simplified training version, not a regulatory standard.

## The scenario

**Bank Kempenland** (fictional) gets 3,000 transaction-monitoring alerts a month. Its rules engine sends almost everything to the MLRO (Money Laundering Reporting Officer), and analysts spend most of their time closing false positives. A vendor demo of an "AI analyst" impressed the board.

Before anything goes near production, **Model Risk Management** wants an independent benchmark: *Is the AI better than the rules? Does it ever miss a suspicious case? Can we trust its reasons? What does it cost?*

You build that benchmark.

## What you will achieve

- Understand a **golden set**: labelled cases with a clear labelling rule, and audit the labels yourself.
- Measure an AI agent with **risk-weighted metrics**: SAR recall (missed SARs), over-escalation, typology F1, schema validity, **evidence validity** (hallucinated ids), latency, cost.
- Benchmark three systems: **rules engine vs prompt v1 vs prompt v2**, then **several models**.
- Use **release gates** agreed with the risk owner, and do **error analysis** with a confusion matrix.
- Add a **guardrail**, use an **LLM judge** carefully, and write a **model-risk memo**.

**Deliverables:** `output/benchmark.md`, a label audit, one prompt or guardrail improvement with before/after numbers, and `templates/model_risk_memo.md`.

## Files

| File | Purpose |
|---|---|
| `data/generate_alerts.py` | Creates `data/alerts.jsonl`: 40 alerts (12 SAR, 10 request-info, 18 false positives) with golden labels |
| `data/aml_typology_guide.md` | The triage guide: 4 typologies and the disposition rule |
| `indicators.py` | The guide's typology rules as code (used by prompt v2 and to verify the labels) |
| `rules_baseline.py` | The bank's current static rules |
| `aml_agent.py` | The AI triage agent (structured JSON output) |
| `prompts/v1.txt`, `prompts/v2.txt` | Two prompt versions |
| `evaluate.py` | Benchmark harness |
| `release_gates.yaml`, `pricing.yaml` | Gates agreed with MLRO / MRM; token prices for cost |

---

## Step 1: Understand the task and the labels (15 min)

💻
```bash
python data/generate_alerts.py
```
👀 `written alerts.jsonl: 40 alerts · close_false_positive=18, request_info=10, escalate_sar=12`

▶ **Do:** read `data/aml_typology_guide.md`. Then fill `templates/label_audit.csv`: for the 5 listed alerts, look at the transactions (`python -c "import json;[print(json.dumps(a,indent=1)) for a in map(json.loads,open('data/alerts.jsonl')) if a['alert_id']=='AL-011']"`) and decide the disposition **yourself** before you look at `golden`.

🧠 **Think:** where you disagreed, is the label wrong or the guide unclear? A benchmark is only as good as its golden set. In real projects, two analysts label independently and you measure agreement.

💻 Verify that the labels follow the guide exactly:
```bash
python indicators.py
```
👀 `indicator rules disagree with golden labels on 0 alerts`

## Step 2: Run the agent on one alert (10 min)

💻
```bash
python aml_agent.py AL-012 --prompt v1
python aml_agent.py AL-012 --prompt v2
```

👀 JSON with `disposition`, `typologies`, `risk_score`, `evidence_txn_ids`, `rationale`, and the golden label below for comparison.

▶ **Do:** open both prompts in `prompts/`. What does v2 give the model that v1 does not? Note: `build_prompt()` removes the `golden` field: never leak the answer to the system under test.

## Step 3: First benchmark: rules vs v1 vs v2 (20 min)

💻
```bash
python evaluate.py
```

👀 One line per alert per system (✓/✗), then the benchmark table. With the offline mock:

| Metric | rules | v1 | v2 | Gate |
|---|---|---|---|---|
| disposition_accuracy | 30% | 68% | 98% | ≥ 85% |
| sar_recall | 100% | 92% | 100% | ≥ 95% |
| over_escalation_rate | 96% | 18% | 0% | ≤ 15% |
| evidence_validity | 100% | 100% | 95% | ≥ 98% |
| release gates | ❌ | ❌ | ❌ evidence_validity | |

With a real model your numbers will differ. **That is the point of a benchmark.**

▶ **Do:** read the metric definitions in `metrics()` in `evaluate.py`, then answer:
1. The rules engine has **100% SAR recall**. Why is it still not good enough? (Hint: over-escalation × 3,000 alerts/month.)
2. Why is `sar_recall` a gate but `fp_closed_correctly` is not?
3. Why can **accuracy alone** be misleading here? (Hint: what would "always close" score?)

## Step 4: Error analysis (15 min)

▶ **Do:** open `output/benchmark.md` (confusion matrices) and `output/errors_v1_qwen2.5-7b.md` and `output/errors_v2_qwen2.5-7b.md` (the file names follow your model).

For each error, classify the **cause**:

| Cause | Example | Typical fix |
|---|---|---|
| Missing knowledge | v1 does not know the 10k threshold rule | Put the guide in the prompt |
| Calculation | adds up transactions wrongly | Compute in code, give numbers to the model |
| Reasoning | finds the typology, picks the wrong disposition | Clearer decision table, examples |
| Hallucination | cites `T99999`, which is not in the alert | Validate in code (guardrail) |
| Format | invalid JSON or enum | JSON mode, schema, retries |

🧠 **Think:** v2 has a **reasoning miss** on AL-030. Which typology did it miss, and what would be the consequence in production?

## Step 5: Benchmark models (15 min)

💻
```bash
ollama pull qwen2.5:3b && ollama pull llama3.1:8b     # if not done in Module 4
python evaluate.py --systems v2 --models qwen2.5:3b,qwen2.5:7b,llama3.1:8b
```

👀 One column per model. Compare SAR recall, evidence validity, latency p95 and tokens. With the offline mock all models behave identically (it ignores the model name), so do this step with Ollama or an API.

💻 On a cheap API, set prices in `pricing.yaml` and compare `cost_per_1k_alerts_eur`.

🧠 **Think:** a model that is 3% more accurate and 4× slower: which do you choose for 3,000 alerts/month? Who decides?

## Step 6: Add a guardrail (10 min)

▶ **Do:** read `guard_evidence()` in `aml_agent.py`. It removes cited ids that do not exist and records them in `guard_removed_ids`.

💻
```bash
python evaluate.py --systems v2 --guard
```
👀 `evidence_validity 100%` and `release gates ✅ PASS`.

🧠 **Think:** the guardrail makes the gate pass, but the model **still hallucinated**. Should the hallucination rate still be reported to Model Risk? (Yes: count `guard_removed_ids` and monitor it in production.)

## Step 7: Improve and measure (15 min)

▶ **Do:** create `prompts/v3.txt` (copy v2) and make one change aimed at an error you found in Step 4, for example a worked example, a stricter decision table, or "list each typology rule and whether it fired before deciding".

💻
```bash
python evaluate.py --systems v2,v3 --guard
```

Keep v3 only if it improves a gate metric **without** making SAR recall worse.

## Step 8: LLM judge (optional, 5 min)

💻 `python evaluate.py --systems v1,v2 --judge`

👀 `judge_faithfulness_1to5` per system. The judge scores whether the rationale is specific and supported. The offline judge is a keyword stand-in; a real model reads the transactions.

🧠 **Think:** before trusting a judge for a release decision you must **calibrate** it: score 20 rationales yourself and compare. What agreement would you require?

## Step 9: Model-risk memo (10 min)

▶ **Do:** complete `templates/model_risk_memo.md` with your benchmark table, top risks, comparison with the rules engine, and a recommendation (not ready / supervised pilot / pilot with sampling).

---

## ✅ Self-check

💻 `python check_lab.py` should end with `13/13 checks passed`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `schema_valid_rate` low | Small models break JSON. Check `errors_*.md`; JSON mode is on, try `qwen2.5:7b` |
| `KeyError` on an alert id | Ids are `AL-001` … `AL-040` |
| Benchmark takes long | `--limit 10` for a quick run; full runs on a laptop CPU take 5–15 min per model |
| Cost shows 0.00 | Local models are free; set prices in `pricing.yaml` for API models |

## 🚀 Stretch goals

1. **Bigger golden set:** change the seed and plan in `generate_alerts.py` to make 200 alerts; how stable are the metrics (confidence intervals)?
2. **Langfuse / Phoenix:** log each run as a dataset experiment and compare versions in a UI (`docker compose` from the Langfuse repo).
3. **Adversarial alerts:** create alerts that sit exactly on the rule boundaries (9,999.99 EUR, 2-day gap, 89% pass-through) and add them to the golden set.

## How you are assessed

| Criterion | Evidence |
|---|---|
| Sound evaluation design | Label audit, metric choices explained, gates applied |
| Benchmark executed | `benchmark.md` with rules, prompt versions and at least two models |
| Error analysis | Errors classified by cause with a matching fix |
| Risk communication | Model-risk memo with a clear, conditional recommendation |
