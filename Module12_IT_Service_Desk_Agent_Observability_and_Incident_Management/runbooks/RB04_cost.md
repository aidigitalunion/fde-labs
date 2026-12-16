# RB04 — Cost: tokens per ticket above SLO

1. **Which step?** `dashboard.py` → "Avg input tokens" per span. Classification or answer?
2. **Why?** Open one trace (`trace_explorer.py --last`). Is the KB returning far more text than one article?
3. **Mitigate:** cap the context: `max_context_chars: 1500`. Then fix the retrieval bug.
4. **Quantify:** extra tokens × tickets per month × price per token = cost of the incident (put it in the report).
