# Module 12 Lab: IT Service Desk Agent — Observability and Incident Management

**Industry:** IT services · **Time:** 120 minutes · **Work in:** teams of 3 (incident commander, investigator, communications) · **Cost:** €0

> ⚠️ Tickets, users and services are **synthetic**.

## The scenario

**Kempen Group IT** (fictional) runs an AI agent that handles first-line service-desk tickets: it classifies them, searches the knowledge base, checks service status, escalates security and P1 tickets to humans, and answers the user. It handles 2,000 tickets a week.

Last month it silently mis-routed phishing reports as "access" tickets for two days. Nobody noticed until an auditor asked. The CIO now wants: **you see problems before users do, you know where they come from, and you have a practised incident process.**

## What you will achieve

- Instrument an agent with **OpenTelemetry**: one **trace per ticket**, spans for each LLM and tool call, **GenAI semantic-convention attributes** (model, tokens), and **trace-correlated logs**.
- Define **SLIs and SLOs** for an AI system: availability, latency, tool errors, **quality** (classification accuracy), **cost** (tokens), escalation rate. Compute the **error-budget burn**.
- Detect four realistic failure modes from telemetry: **provider latency, tool outage, prompt regression (silent quality drop), cost spike**.
- Run an **incident drill** with a hidden fault: detect → diagnose → mitigate with a runbook → verify → write a **blameless post-incident review**.

**Deliverables:** your diagnosis of the mystery incident with evidence (trace ids), before/after dashboards, and `templates/incident_report.md`.

## Files

| File | Purpose |
|---|---|
| `agent.py` | The instrumented agent (one ticket = one trace) |
| `telemetry.py` | OpenTelemetry setup: JSONL span exporter (+ optional OTLP to Jaeger/Phoenix), logs with `trace_id` |
| `simulate_traffic.py` | Runs a batch of tickets, optionally with a fault (or a hidden 🎲 one) |
| `dashboard.py` | SLIs from traces vs `slo.yaml`, alerts, error budget, breakdown by span |
| `trace_explorer.py` | Trace trees: last, slowest, failed, by id |
| `config.yaml` | Runtime levers you change to mitigate |
| `slo.yaml` | Agreed SLOs |
| `runbooks/` | One runbook per alert type |
| `templates/` | Incident report and severity matrix |

---

## Step 1: One ticket, one trace (15 min)

💻
```bash
python data/generate_tickets.py
python agent.py "VPN keeps disconnecting every 5 minutes"
python trace_explorer.py --last
```

👀 The JSON reply, then a trace tree:
```
ticket.handle             45.2 ms  id=INC-DEMO category=network priority=P3 outcome=answered ...
  └─ chat classify        16.1 ms  model=qwen2.5:7b input_tokens=46 output_tokens=15
  └─ tool kb_search        0.0 ms  attempt=1
  └─ tool service_status   0.1 ms
  └─ chat answer          28.9 ms  model=qwen2.5:7b input_tokens=97 output_tokens=60
```

▶ **Do:** open `output/spans.jsonl` (one line per span) and `output/agent.log`. Find the same `trace_id` in both. Then read `llm_call()` in `agent.py`: which `gen_ai.*` attributes are set and why are they standardised?

🟢 **Optional — live trace UI:** start Jaeger or Phoenix (commands at the top of `telemetry.py`), `pip install opentelemetry-exporter-otlp`, set `OTEL_EXPORTER_OTLP_ENDPOINT`, and run the agent again. The same spans appear in the UI.

## Step 2: SLOs and a normal day (15 min)

▶ **Do:** read `slo.yaml`. For each SLI write down **who** in the business cares about it (service owner, CISO, finance…).

💻
```bash
python simulate_traffic.py --tag baseline
python dashboard.py --tag baseline
```

👀 60 tickets, all SLIs `🟢 ok`, error-budget burn `0.0×`, and a breakdown per span type.

🧠 **Think:** `classification_accuracy` needs labelled tickets. In production you rarely have labels. How would you measure it? (Sample review by an analyst, user feedback, LLM judge, delayed labels from ticket closure codes.)

> With a real local model, latency and tokens are much higher: run the baseline first and re-baseline `latency_p95_ms` and `tokens_per_ticket` in `slo.yaml` (p95 × 1.5).

## Step 3: Learn the four failure modes (20 min)

Run each fault, look at the dashboard, and find the evidence in the traces. Fill the table.

💻
```bash
python simulate_traffic.py --tag f1 --fault latency
python dashboard.py --tag f1 --compare baseline
python trace_explorer.py --tag f1 --slowest 2
```
Repeat with `--fault kb_outage` (tag f2), `--fault model_drift` (f3) and `--fault cost_spike` (f4). For f2 also try `python trace_explorer.py --tag f2 --errors`.

| Fault | Alert(s) that fire | Span that shows the cause | What a user would notice |
|---|---|---|---|
| latency | | | |
| kb_outage | | | |
| model_drift | | | |
| cost_spike | | | |

👀 Expected alerts offline: latency → `latency_p95_ms`; kb_outage → `availability` + `tool_error_rate` with a **fast error-budget burn**; model_drift → `classification_accuracy` only; cost_spike → `tokens_per_ticket` only.

🧠 **Think:** `model_drift` produces **no errors and no slowness**. Without a quality SLI, how long would it go unnoticed? Which ticket category does it break, and why is that the dangerous one?

## Step 4: Incident drill 🎲 (35 min)

Roles: **Incident commander** (decides, keeps time), **Investigator** (dashboard, traces, logs), **Comms** (status updates, timeline).

💻 The instructor (or one of you, without looking) starts the incident:
```bash
python simulate_traffic.py --tag incident --mystery
```

1. **Detect (5 min):** `python dashboard.py --tag incident --compare baseline`. Which alerts fire? Set a severity with `templates/severity_matrix.md`.
2. **Diagnose (10 min):** follow the matching runbook in `runbooks/`. Collect **evidence**: 2 trace ids, the span, the attribute or exception that shows the cause.
3. **Mitigate (10 min):** change **one** lever in `config.yaml` (as the runbook says), then verify:
   ```bash
   python simulate_traffic.py --tag mitigated --fault <the fault you diagnosed>
   python dashboard.py --tag mitigated --compare incident
   ```
   👀 All SLIs `🟢 ok`.
4. **Confirm:** `python simulate_traffic.py --reveal`. Were you right?
5. **Comms:** every 10 minutes, Comms writes a 3-line status update (impact, what we know, next update).

Reset `config.yaml` afterwards (or keep the mitigation and discuss: is it a permanent fix or a workaround?).

## Step 5: Post-incident review (15 min)

▶ **Do:** complete `templates/incident_report.md`: impact in numbers (tickets, SLO values, burn rate, cost), timeline, evidence, root cause with 5-Why, and **at least one action each** to *prevent*, *detect faster* and *mitigate faster*.

📣 3-minute readout to the "CIO" (instructor).

---

## ✅ Self-check

💻 `python check_lab.py` should end with `35/35 checks passed` (about 1 minute: it runs every fault and every mitigation).

## Troubleshooting

| Symptom | Fix |
|---|---|
| `no tickets with run tag` | Run `simulate_traffic.py --tag <name>` first; tags are case-sensitive |
| Dashboard mixes old runs | Use a new tag, or delete `output/spans.jsonl` to start clean |
| OTLP exporter error | `pip install opentelemetry-exporter-otlp`; endpoint `http://localhost:4318` for HTTP |
| Real model: everything breaches latency | Re-baseline `slo.yaml` (Step 2 note) |
| `kb_outage` numbers differ between runs | It fails randomly (~50% per call). That is realistic: look at rates, not single tickets |

## 🚀 Stretch goals

1. **Metrics pipeline:** add OpenTelemetry **metrics** (counter `tickets_total{outcome}`, histogram `ticket_duration_ms`) with an OTLP exporter → Prometheus → Grafana; build the same dashboard there.
2. **Burn-rate alerting:** implement multi-window alerts (e.g. 1 h and 6 h windows) as in the Google SRE workbook.
3. **Langfuse or Phoenix:** send the traces there and use its built-in LLM views (tokens, cost, prompt versions); add user-feedback scores to traces.
4. **Synthetic probe:** a scheduled job sends 5 known tickets every 10 minutes and alerts if a security ticket is not escalated.

## How you are assessed

| Criterion | Evidence |
|---|---|
| Instrumentation understood | Explain the trace tree, GenAI attributes and log correlation |
| SLO thinking | SLIs mapped to stakeholders; quality and cost SLIs justified |
| Diagnosis with evidence | Correct mystery diagnosis with trace ids and the decisive span |
| Incident practice | Mitigation verified with data; blameless report with prevent/detect/mitigate actions |
