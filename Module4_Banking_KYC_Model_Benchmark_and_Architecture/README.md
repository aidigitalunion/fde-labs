# Module 4 Lab: Banking KYC Model Benchmark and Architecture Designer

**Industry:** Banking · **Time:** 90 minutes · **Work in:** pairs · **Cost:** €0 local (or cents with an API)

## The scenario

**NordBank** (fictional) onboards **200,000 customers a year**. Analysts re-type data from onboarding documents into the KYC system. The bank wants AI extraction, but the Head of Compliance sets three rules:

- "No PEP may ever be missed."
- "Personal data stays in the EU."
- "Show me evidence, not a vendor brochure."

Your job: **benchmark open models on the bank's own task**, design the architecture, and write the decisions down as ADRs.

## What you will achieve

- Build a **benchmark harness**: field accuracy, exact match, PEP recall, valid-JSON rate, p50/p95 latency, cost per 1,000 documents.
- Compare 2–3 open models **on your own data**, not on leaderboards.
- Implement **validation-based routing** (small model first, escalate to large) and measure the cost/quality trade-off.
- Draw the **reference architecture** and write **3 Architecture Decision Records**.

**Deliverables:** `output/model_scorecard.md`, `output/routing_report.md`, `templates/architecture.mmd` (completed), `templates/ADR_template.md` (3 ADRs).

## Files

| File | Purpose |
|---|---|
| `data/kyc_cases.jsonl` | 40 synthetic onboarding documents with gold labels (fictional people) |
| `models.yaml` | Models to compare, with price per 1M tokens (0 for local) |
| `kyc_extract.py` | Prompt, JSON parsing, validation rules, scoring |
| `benchmark.py` | Runs the benchmark and builds the scorecard |
| `router.py` | Small→large routing experiment |
| `templates/` | Architecture diagram (Mermaid) and ADR template |

## Before you start: pull the models (do this at the start; downloads take time)

```bash
ollama pull qwen2.5:3b
ollama pull qwen2.5:7b
ollama pull llama3.1:8b      # optional third model
```

If your laptop is slow, use only `qwen2.5:3b` and `qwen2.5:7b`, and `--n 10`.

---

## Step 1: Know the task and the gold data (5 min)

▶ **Do:** open `data/kyc_cases.jsonl`. Look at 3 documents and their `gold` labels. Note the **four different date formats**. Which fields do you think models will get wrong?

## Step 2: Read the scoring rules (5 min)

▶ **Do:** open `kyc_extract.py`. Find `validate()` (deterministic checks) and `score()` (comparison with gold).

🧠 **Think:** why is `is_pep` scored separately? *(Because missing a PEP is a compliance failure, not a typo.)*

## Step 3: Run the benchmark (20 min, mostly waiting)

💻
```bash
python benchmark.py --n 20
```

👀 Per model, a progress line for each document with accuracy and latency. Then a scorecard table.

While it runs, discuss with your partner: what threshold would the Head of Compliance accept?

✅ **Checkpoint:** `output/model_scorecard.md` shows one row per model. Fill in:

| Model | Field accuracy | PEP correct | p95 latency | Most-missed field |
|---|---|---|---|---|
| | | | | |

## Step 4: Analyse the errors (10 min)

▶ **Do:** open `output/benchmark_runs.csv` in Excel and filter `exact_match = False`. Look at `wrong_fields`.
- Are the errors **format** errors (dates) or **meaning** errors (wrong PEP)?
- Which errors could a rule catch, and which could not?

🚀 Improve `SYSTEM` in `kyc_extract.py` (for example, give a date example), run `python benchmark.py --models qwen2.5:3b --n 20` again and compare. Prompt changes are experiments: measure them.

## Step 5: Routing experiment (15 min)

💻
```bash
python router.py --small qwen2.5:3b --large qwen2.5:7b --n 20
```

👀 For each document, either `small` or `small→large` with the reason, then a comparison table: accuracy, latency, relative cost and escalation rate.

🧠 **Think:**
- At 200,000 documents a year, what does the cost difference mean?
- Which errors pass the checks **undetected**? A wrong but well-formed value, such as a missed PEP.
- What control would you add for those? A rule, a second model, or human review when `is_pep=true` or when the occupation suggests public office?

## Step 6: Draw the architecture (15 min)

▶ **Do:** open `templates/architecture.mmd`, paste it into **https://mermaid.live** and complete the TODOs:
- the large model's location (EU region? self-hosted?)
- identity and access
- monitoring and the evaluation set
- where humans review

Export it as PNG or SVG.

## Step 7: Write three ADRs (15 min)

▶ **Do:** complete `templates/ADR_template.md`: model choice, routing strategy, hosting and human oversight. **Paste the evidence** from your scorecard and routing report.

## Step 8: Defend your decision (5 min)

▶ **Do:** present your ADR-001 in 2 minutes to another pair acting as the Head of Compliance. They must ask: "What happens when the model misses a PEP?"

---

## ✅ Self-check

💻 `python check_lab.py` runs offline with a simulated model and should end with `6/6 checks passed`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `model "llama3.1:8b" not found` | `ollama pull llama3.1:8b`, or run `--models qwen2.5:3b,qwen2.5:7b` |
| Very slow (> 30 s per doc) | Use `--n 10`, close other apps, or benchmark a cheap API model instead |
| Old results mixed in the scorecard | Delete `output/benchmark_runs.csv` to start fresh |
| Want to compare local with API models | Run the benchmark twice with different `LLM_PROVIDER`; rows are appended and the scorecard shows both |

## 🚀 Stretch goals

1. Add an API model to `models.yaml` with its real price, and compare cost per 1,000 docs with local.
2. Add a **confidence check** to `validate()`: does the nationality appear in the document text? Does the name?
3. Put **LiteLLM proxy** (`pip install 'litellm[proxy]'`) in front of Ollama and point `LLM_BASE_URL` at it. You now have a real AI gateway with logging and fallback.

## How you are assessed

| Criterion | Evidence |
|---|---|
| Evidence-based model choice | Scorecard with at least 2 models; error analysis |
| Cost/quality reasoning | Routing results translated into yearly cost and risk |
| Architecture completeness | Identity, gateway, human review and monitoring shown |
| Decision quality | 3 ADRs with options, evidence, consequences and review triggers |
