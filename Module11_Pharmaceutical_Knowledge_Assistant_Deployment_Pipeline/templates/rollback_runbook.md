# Rollback runbook — SOP Assistant

**Trigger rollback when:** smoke test fails · error rate > 1 % for 5 min · quality-gate regression found in production sampling · QA requests it.

## Kubernetes (kind / any cluster)
```bash
kubectl -n sop-assistant rollout history deployment/sop-assistant      # find the last good revision
kubectl -n sop-assistant rollout undo deployment/sop-assistant          # previous revision
kubectl -n sop-assistant rollout undo deployment/sop-assistant --to-revision=<N>
kubectl -n sop-assistant rollout status deployment/sop-assistant
python scripts/smoke_test.py http://localhost:8080
```

## OpenTofu
```bash
cd infra/opentofu && tofu apply -var image=<previous image tag>
```

## Docker Compose (single host)
```bash
docker compose down && git checkout <last good tag> && docker compose up -d --build
```

## After rollback
1. Record: time, version rolled back from/to, reason, who decided (deviation record if GxP-relevant).
2. Freeze further deploys until root cause is known.
3. Add a test that would have caught it (unit, quality gate or smoke).
