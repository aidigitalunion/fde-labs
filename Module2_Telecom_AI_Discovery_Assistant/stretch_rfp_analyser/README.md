# Stretch: analyse a customer RFP with an LLM

An optional extra for Module 2. The (fictional) City of Meerhoven RFP is a written discovery input: use the model to structure it, then use your own judgement for what it misses.

```bash
python rfp_analyser.py                                   # reads data/rfp_meerhoven_citizen_services.pdf
python rfp_analyser.py --file data/rfp_meerhoven_citizen_services.md
python rfp_analyser.py --prompt my_prompt.txt            # your improved prompt (keep {section} in it)
```

1. **Read it yourself first** (5 min): the 3 numbers that matter, who could block the project, one unwritten need.
2. **Run the analyser** and open `output/rfp_brief.md`.
3. **Fact-check** every line: ✔ correct, ✖ wrong or invented, ➕ missing. Did it catch EU data residency, human decisions on permits, the works council, the €180,000 cap and the 16-week pilot?
4. **Improve the prompt** (source quotes, a checklist, "say not found rather than guess") and count again.
5. Fill in `customer_needs_vs_fde_response.md`.
