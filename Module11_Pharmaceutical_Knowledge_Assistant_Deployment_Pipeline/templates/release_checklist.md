# Release checklist (change control)

| # | Check | Evidence | ✔ |
|---|---|---|---|
| 1 | Change request approved, scope described | CR id | |
| 2 | Lint + unit/API tests pass | CI run link | |
| 3 | Quality gate meets thresholds (citation ≥ 90 %, facts ≥ 80 %, refusal 100 %) | `eval_scores.json` | |
| 4 | Image scanned, no CRITICAL vulnerabilities | Trivy step | |
| 5 | Deployed to test environment; smoke test passed | CI log | |
| 6 | Load test thresholds met (p95, error rate) | k6 summary | |
| 7 | SOP content hashes match the approved SOP versions | release record | |
| 8 | Rollback tested (undo + smoke test) in the test environment | log | |
| 9 | QA approval in the `production` environment gate | GitHub approval | |
| 10 | Release record archived | `release_record_<version>.md` | |
