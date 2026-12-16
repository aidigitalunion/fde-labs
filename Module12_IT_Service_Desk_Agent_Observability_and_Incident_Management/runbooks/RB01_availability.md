# RB01 — Availability / tool errors

**Alert:** `availability` below SLO or `tool_error_rate` above SLO.

1. **Scope:** `python dashboard.py --tag <run>` → which span has errors in "Breakdown by step"?
2. **Evidence:** `python trace_explorer.py --tag <run> --errors` → read the exception message on the failing span. Join with logs: search the `trace_id` in `output/agent.log`.
3. **Mitigate (stop the bleeding first, root cause later):**
   - KB service failing → set `kb_cache: true` in `config.yaml` (answers from cached articles; accept they may be slightly stale).
   - Still failing → raise `kb_retries` to 2 (watch latency!).
4. **Verify:** re-run traffic with the mitigation and confirm both SLIs are green.
5. **Communicate:** status update to the service owner (template in `templates/incident_report.md`).
