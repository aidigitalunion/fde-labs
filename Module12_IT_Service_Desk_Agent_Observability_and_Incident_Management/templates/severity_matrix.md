# Severity matrix — service-desk agent

| Sev | Definition | Example | Response |
|---|---|---|---|
| SEV1 | Safety/security impact, or agent unavailable for everyone | Security tickets not escalated; availability < 80 % | Page on-call now, incident commander, updates every 30 min |
| SEV2 | Major SLO breach, many users affected | Availability < 99 %, tool errors > 10 % | On-call within 30 min, updates hourly |
| SEV3 | Single SLO breach, workaround exists | Latency or cost above SLO | Next business hours |
| SEV4 | Minor, no user impact | One flaky tool call | Backlog |
