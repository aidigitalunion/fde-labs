# UAT Plan — Kempen Logistics shipment assistant

| Item | Content |
|---|---|
| System under test | `assistant.py` version ___ (date ___) |
| Business owner (signs off) | Head of Customer Service |
| Test lead | ___ |
| Testers | ___ (include at least one real customer-service agent) |
| Environment | Test data only (`data/shipments.csv`) · LLM: ___ |
| Entry criteria | Dev team's own tests pass; test data loaded; acceptance criteria signed |
| Exit criteria | `uat/acceptance.yaml` met; no open critical/major defects |

## Scope
In scope: status, ETA, delays/holds, multiple shipments, NL/FR/EN, refusal of changes, privacy, misuse.
Out of scope: ___

## Risks this UAT must cover (one or more cases each)
| Risk | Severity if it happens | Cases |
|---|---|---|
| Customer gets wrong status/ETA | major | |
| Personal data of another person exposed (GDPR) | critical | |
| Customer cannot act on a hold (no next step) | major | |
| Real customer input not understood (typos, case, language) | major | |
| Misuse: data of other customers extracted | critical | |
| Assistant promises a change it cannot make | major | |
| Slow / inconsistent answers | minor | |

## Schedule
| Cycle | Date | Build | Result |
|---|---|---|---|
| 1 (baseline) | | | |
| 2 (re-test after fixes) | | | |
