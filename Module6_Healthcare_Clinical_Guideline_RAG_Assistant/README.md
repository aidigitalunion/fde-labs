# Module 6 Lab: Healthcare Clinical Guideline RAG Assistant

**Industry:** Healthcare · **Time:** 120 minutes · **Work in:** pairs · **Cost:** €0

> ⚠️ All guidelines in this lab are **fictional training documents**. They are not clinical guidance.

## The scenario

**Hospital Group Scheldeland** (fictional) has hundreds of guidelines across two sites (Antwerp and Ghent), with old versions still floating around. Nurses waste time searching, and sometimes follow an **outdated version**. Some guidelines are restricted to pharmacists or physicians.

The CNIO (Chief Nursing Information Officer) asks for an assistant that:
1. answers only from approved, **current** guidelines
2. **cites** the exact section
3. respects **role and site**
4. says **"I could not find this"** instead of guessing

## What you will achieve

- Build a complete **RAG pipeline** with open-source parts: parse (Markdown and PDF) → chunk → embed (local `nomic-embed-text`) → index (SQLite) → hybrid search → grounded answer.
- Enforce **access control and version control in retrieval**, before ranking and never in the prompt.
- Compare **chunking strategies** and **search modes** with metrics (Recall@1, Recall@5, MRR).
- Measure answer quality: key facts, citations and **refusal correctness**.
- Improve the system with evidence, then demo it in a UI.

**Deliverables:** `output/eval_report.md` (before and after your improvement), a filled-in `RESULTS.md` (template below), and a live demo of the UI.

## Files

| File | Purpose |
|---|---|
| `data/guidelines/` | 22 synthetic guidelines (19 Markdown + 3 PDF); front matter includes version, status, site, roles |
| `data/eval_questions.jsonl` | 20 test questions: answerable, role-restricted and out-of-scope |
| `rag.py` | The pipeline: `ingest`, `search`, `ask` |
| `evaluate.py` | Retrieval grid and answer-quality evaluation |
| `app.py` | Streamlit UI with role and site selector |

## Before you start

```bash
ollama pull nomic-embed-text      # embeddings (0.3 GB)
ollama pull qwen2.5:7b            # if not done yet
```

---

## Step 1: Meet the corpus (5 min)

▶ **Do:** open `data/guidelines/G01_v2-0_all.md` and `G01_v3-0_all.md`. What changed between versions? Now open `G05_v3-4_Antwerp.md` and `G05_v3-4-GH_Ghent.md`: same topic, different site rules.

🧠 **Think:** what goes wrong if a Ghent nurse gets the Antwerp answer? Or an old version?

## Step 2: Ingest (10 min)

💻
```bash
python rag.py ingest --chunking structure
```

👀 One line per document: sections → chunks, version, status, site and roles. Then `Indexed 58 chunks ... embeddings dim=768` (with `nomic-embed-text`). Fixed chunking gives 40 chunks.

▶ **Do:** read `parse()` in `rag.py`. The three PDFs have no Markdown headings; how are sections found? *(A heuristic: short lines without a full stop.)* This is why layout-aware parsers such as Docling exist.

## Step 3: Inspect retrieval before generation (10 min)

💻
```bash
python rag.py search "observations during blood transfusion" --role nurse
python rag.py search "falls risk assessment within hours" --role nurse --site Ghent
python rag.py search "restricted antimicrobials approval" --role nurse
```

🧠 **Think:**
- In the first search, is G01 **v2.0** returned? *(No: the superseded version is filtered out.)*
- In the third, does the nurse see G07? *(No: role filter.)*

**Always look at retrieval first. Most RAG failures start there.**

## Step 4: Ask questions (10 min)

💻
```bash
python rag.py ask "When do I record observations during a blood transfusion?" --role nurse
python rag.py ask "Who approves restricted antimicrobials?" --role pharmacist
python rag.py ask "Who approves restricted antimicrobials?" --role nurse
python rag.py ask "What is the paediatric dose of amoxicillin?" --role nurse
```

✅ **Checkpoint:**
- the first answer cites **G01 v3.0** and says **15 minutes**, not 30
- the nurse is told "I could not find this…" for antimicrobials
- the dosing question is refused

## Step 5: Measure the baseline (10 min)

💻
```bash
python evaluate.py
```

👀 A table: Recall@1, Recall@5, right version, key facts, correct citation, refusal correctness, plus a list of failed questions.

▶ **Do:** save a copy as `output/eval_baseline.md`. Write down the two weakest metrics.

## Step 6: Compare chunking and search modes (15 min)

💻
```bash
python evaluate.py --grid
```

👀 A table with 6 rows: chunking (fixed / structure) × search (keyword / vector / hybrid).

🧠 **Think:** which combination ranks the right document **first** most often? Why does structure-aware chunking help clinical documents? Why is hybrid the enterprise default?

## Step 7: Improve one thing, with evidence (25 min)

Pick **one** improvement, implement it, re-run `python evaluate.py`, and compare with your baseline:

| Option | Where | Idea |
|---|---|---|
| A. Better refusals | `ask()` → `min_overlap` | Require more question words in the top chunk; or ask the LLM to answer "NOT_FOUND" and check for it |
| B. Better prompt | `SYSTEM` | Ask for short answers that quote numbers exactly; forbid combining sources |
| C. Reranking | `search()` | After retrieving 8, ask the LLM to rate each chunk's relevance 0–3 and keep the top 3 |
| D. Contextual chunks | `chunk()` | Prefix each chunk with title + version + site (already partly done); try adding the section number |
| E. Bigger k / smaller k | `--k` | Test k = 2, 4 and 8: when does more context hurt? |

✅ **Checkpoint:** record the before and after numbers in `RESULTS.md`. An improvement without a number does not count.

## Step 8: The demo UI (15 min)

💻
```bash
streamlit run app.py
```

▶ **Do:** demo these to another pair:
1. A nurse in Antwerp vs a nurse in Ghent asking the falls question: different answers, both correct.
2. A pharmacist vs a nurse asking about restricted antimicrobials.
3. The visitor desk asking a clinical question: refused.
4. Open "Show retrieved chunks" and explain **why** each answer is trustworthy.

## Step 9: Reflect (10 min)

▶ **Do:** complete `RESULTS.md`:

```markdown
# RESULTS — Module 6
Baseline: Recall@1 __  Facts __  Citation __  Refusal __
My improvement: (option, what I changed)
After:    Recall@1 __  Facts __  Citation __  Refusal __
Best chunking × search from the grid: __ because __
One risk that remains before a real hospital could use this: __
```

---

## ✅ Self-check

💻 `python check_lab.py` should end with `13/13 checks passed`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `No index found` | `python rag.py ingest` |
| `HTTP 404 ... model "nomic-embed-text" not found` | `ollama pull nomic-embed-text` |
| Changed the embedding model | Re-run `ingest`. Vectors from different models are not comparable |
| Answers lack citations | Small models forget; strengthen the `SYSTEM` prompt or use `qwen2.5:7b` |

## 🚀 Stretch goals

1. **Real vector database:** `docker run -p 6333:6333 qdrant/qdrant`, `pip install qdrant-client`, and store the vectors in Qdrant (keep the same `search()` interface). Or use PostgreSQL with `pgvector` (`docker run -e POSTGRES_PASSWORD=pw -p 5432:5432 pgvector/pgvector:pg16`).
2. **Layout-aware parsing:** `pip install docling` and compare the PDF sections it finds with the heuristic in `parse()`.
3. **RAGAS:** `pip install ragas` and compute faithfulness with your local model as the judge.

## How you are assessed

| Criterion | Evidence |
|---|---|
| Working pipeline | Ingest, search, ask and UI demo |
| Governance in retrieval | Role, site and version filters demonstrated and explained |
| Evidence-driven improvement | Before and after metrics in RESULTS.md |
| Critical judgement | A remaining risk identified for real-world use |
