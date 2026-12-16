# RB03 — Quality: classification accuracy or escalation rate out of range

⚠️ Quality incidents are silent: no errors, no slow requests — only wrong answers. Security tickets routed as "access" are a **safety** issue.

1. **What changed?** Compare with the last good run: `python dashboard.py --tag <run> --compare baseline`. Check `model` and `prompt` in the header.
2. **Which categories?** "Predicted category (count / correct)" — which category is over- or under-predicted?
3. **Evidence:** `python trace_explorer.py --tag <run> --slowest 20 | findstr False` (Windows) / `| grep -B3 "correct=False"` to see misclassified tickets.
4. **Mitigate:** roll back the prompt (`prompt_version: v1`) or the model. Manually review security tickets handled since the change.
5. **Prevent:** a prompt change must pass the classification golden set before release (see Module 9 / 11).
