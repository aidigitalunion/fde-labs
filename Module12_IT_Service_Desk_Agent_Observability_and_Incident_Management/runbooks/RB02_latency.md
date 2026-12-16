# RB02 — Latency p95 above SLO

1. **Where is the time?** `dashboard.py` → "Avg ms" per span. Is it `chat classify` / `chat answer` (model) or a `tool` span?
2. **Which traces?** `python trace_explorer.py --tag <run> --slowest 3` — is every LLM span slow or only some? Which `model`?
3. **Mitigate:**
   - LLM provider/model slow → `use_fallback_model: true` (smaller model). Check `classification_accuracy` afterwards: a faster model can be a worse one.
   - Context very large (high input tokens) → see RB04.
4. **Verify** p95 and quality SLIs after the change.
