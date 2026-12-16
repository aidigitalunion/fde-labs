# Module 11 Lab: Pharmaceutical Knowledge Assistant Deployment Pipeline

**Industry:** Pharma (GxP) · **Time:** 150 minutes · **Work in:** pairs · **Cost:** €0 (GitHub free tier)

> ⚠️ "Kempen Pharma" and its SOPs are **fictional training documents**, not real GMP procedures.

## The scenario

**Kempen Pharma** (fictional) has a working prototype of an SOP assistant: QA staff ask "within how many hours must a deviation be recorded?" and get an answer with the SOP citation. It runs on a developer's laptop.

The Head of Quality says: *"Nothing runs in a GxP environment unless I can see exactly what was released, how it was tested, who approved it, and how we roll it back."*

Your job: take the prototype to a **repeatable, tested, scanned, deployable, roll-back-able** service.

## What you will achieve

- Make a service **production-shaped**: health and readiness endpoints, version endpoint, env-based config, structured logs, Prometheus metrics, input limits.
- Use **three test layers**: unit/API tests, an **AI quality gate** on golden questions, and a **post-deploy smoke test**.
- **Containerise** it (multi-stage, non-root, healthcheck) and run it with **Docker Compose** next to Ollama.
- **Deploy to Kubernetes** locally with **kind**, with probes, resource limits and rolling updates, and **roll back**.
- Describe the same deployment as **infrastructure-as-code** with **OpenTofu**.
- Run a **CI/CD pipeline** in GitHub Actions: lint → tests → quality gate → build → **Trivy** scan → deploy to kind → smoke + **k6** load test → release record with a **human approval gate**.

**Deliverables:** a green pipeline run (screenshot or link), `output/release_record_<version>.md`, a rollback demonstration, and a completed `templates/release_checklist.md`.

## Tools (all free and open source)

| Tool | Needed for steps | Install |
|---|---|---|
| Python 3.11+ | 1–3 | already set up |
| Docker Desktop (or Docker Engine / Podman) | 4–5 | docker.com |
| kind + kubectl | 5 | `winget install Kubernetes.kind Kubernetes.kubectl` · `brew install kind kubectl` |
| OpenTofu | 5 (optional) | `winget install OpenTofu.Tofu` · `brew install opentofu` |
| k6 | 5 (optional) | `winget install k6` · `brew install k6` |
| GitHub account | 6 | github.com |

> 🔎 **What was verified when this lab was built:** Steps 1–3 run offline and pass `check_lab.py`. The Dockerfile, Compose file, Kubernetes manifests, OpenTofu file and workflow are checked for structure and valid YAML, but **Docker, kind, OpenTofu, k6 and GitHub Actions could not be executed** in the build environment. Do Steps 4–6 once yourself (instructor) before class.

## Files

| Path | Purpose |
|---|---|
| `app/main.py` | FastAPI service: `/health`, `/ready`, `/version`, `/ask`, `/metrics` |
| `app/llm.py` | Copy of `../common/llm.py` so the image is self-contained |
| `data/sops/` | 5 SOPs; `data/golden_questions.jsonl` = 11 golden questions |
| `tests/` | `test_api.py` (8 tests), `test_eval_gate.py` (quality gate) |
| `Dockerfile`, `.dockerignore`, `docker-compose.yml` | Container build and local stack |
| `k8s/` | kind cluster config, Namespace, ConfigMap, Deployment, Service, HPA |
| `infra/opentofu/main.tf` | Same deployment as infrastructure-as-code |
| `.github/workflows/pipeline.yml` | CI/CD pipeline |
| `loadtest/k6.js` | Load test with pass/fail thresholds |
| `scripts/smoke_test.py`, `scripts/release_record.py` | Post-deploy check; GxP-style release evidence |
| `templates/` | Release checklist and rollback runbook |

---

## Step 1: Run the service (10 min)

💻
```bash
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```
Open **http://localhost:8000/docs** and try `POST /ask` with `{"question": "Within how many hours must a deviation be recorded?"}`.

👀 An answer containing "24 hours" with the citation `[SOP-QA-012 §Recording]`, `refused: false`, and a `request_id`. Also open `/ready`, `/version` and `/metrics`. In the terminal: one JSON log line per request.

▶ **Do:** ask "What is the canteen menu?" → `refused: true`. Find `MIN_SCORE` in `app/main.py`: what happens to refusals if you set the env var `MIN_SCORE=0`?

🧠 **Think:** why are `/health` (liveness) and `/ready` (readiness) different endpoints? What should Kubernetes do when each one fails?

## Step 2: Three layers of tests (15 min)

💻
```bash
pytest -q tests/test_api.py                # 8 passed — fast, offline, every commit
pytest -q -s tests/test_eval_gate.py       # QUALITY GATE {"citation_accuracy": 1.0, "fact_recall": 1.0, "refusal_accuracy": 1.0}
```

▶ **Do:** read the thresholds at the top of `tests/test_eval_gate.py`. Then **break the quality on purpose**: in `data/sops/SOP-QA-012_Deviation_Handling.md`, change "24 hours" to "48 hours" and re-run the gate. It fails: the golden question still expects 24. Restore the file.

🧠 **Think:** in a GxP setting, who owns the golden questions and the thresholds? (QA, not the developers.)

💻 With a real model (slower, run before a release):
```bash
EVAL_PROVIDER=ollama pytest -q -s tests/test_eval_gate.py         # Windows PowerShell: $env:EVAL_PROVIDER="ollama"; pytest ...
```

## Step 3: Smoke test and release record (10 min)

With the service still running from Step 1:
💻
```bash
python scripts/smoke_test.py http://localhost:8000
python scripts/release_record.py --version 1.0.0 --image sop-assistant:1.0.0 --approver "Your Name"
```

👀 `SMOKE TEST PASSED` (4 checks) and `output/release_record_1.0.0.md` with commit, image, test results, quality-gate scores and a **hash of every SOP file**.

🧠 **Think:** why hash the SOP files? (The knowledge base is part of the validated system. A changed SOP changes the answers, just like a code change.)

## Step 4: Container (20 min)

💻
```bash
docker build -t sop-assistant:1.0.0 --build-arg APP_VERSION=1.0.0 .
docker run --rm -p 8000:8000 -e LLM_PROVIDER=mock sop-assistant:1.0.0
python scripts/smoke_test.py http://localhost:8000 --expect-version 1.0.0
```

▶ **Do:** read the `Dockerfile` line by line: two stages, `USER 10001`, `HEALTHCHECK`, build args written into OCI labels. Check: `docker image inspect sop-assistant:1.0.0 --format '{{.Config.User}} {{json .Config.Labels}}'`.

💻 Full local stack with a real model:
```bash
docker compose up --build -d
docker compose exec ollama ollama pull qwen2.5:3b
python scripts/smoke_test.py http://localhost:8000
```

## Step 5: Kubernetes with kind, IaC, load test, rollback (35 min)

💻 Cluster and deploy:
```bash
kind create cluster --name pharma --config k8s/kind-config.yaml
kind load docker-image sop-assistant:1.0.0 --name pharma
kubectl apply -f k8s/namespace.yaml -f k8s/configmap.yaml -f k8s/deployment.yaml -f k8s/service.yaml
kubectl -n sop-assistant rollout status deployment/sop-assistant
kubectl -n sop-assistant get pods
python scripts/smoke_test.py http://localhost:8080          # kind maps NodePort 30080 → localhost:8080
```
👀 Two pods `Running` and `READY 1/1`; smoke test passed.

💻 Load test:
```bash
k6 run -e BASE_URL=http://localhost:8080 loadtest/k6.js
```
👀 Thresholds `http_req_failed` and `http_req_duration p(95)` shown with ✓.

💻 **Release a bad version and roll back:**
```bash
docker build -t sop-assistant:1.0.1 --build-arg APP_VERSION=1.0.1 .
kind load docker-image sop-assistant:1.0.1 --name pharma
kubectl -n sop-assistant set image deployment/sop-assistant app=sop-assistant:1.0.1
kubectl -n sop-assistant patch configmap sop-assistant-config -p '{"data":{"MIN_SCORE":"99"}}'   # simulate a bad config: everything refused
kubectl -n sop-assistant rollout restart deployment/sop-assistant && kubectl -n sop-assistant rollout status deployment/sop-assistant
python scripts/smoke_test.py http://localhost:8080          # FAIL answer cites SOP-QA-012 → "roll back"
```
Now follow `templates/rollback_runbook.md`: restore `MIN_SCORE` to `1.5`, `kubectl -n sop-assistant rollout undo deployment/sop-assistant`, and run the smoke test again until it passes.

🧠 **Think:** the image was fine; the **config** broke it. Is the ConfigMap under change control in your pipeline?

💻 Optional, the same deployment with OpenTofu (to a separate namespace):
```bash
cd infra/opentofu
tofu init
tofu plan  -var image=sop-assistant:1.0.0
tofu apply -var image=sop-assistant:1.0.0
kubectl -n sop-assistant-tofu get pods
tofu destroy -var image=sop-assistant:1.0.0
```

## Step 6: CI/CD pipeline on GitHub (35 min)

1. Create a new **public** GitHub repository (Actions minutes are free for public repos).
2. Copy the **contents of this module folder** into the root of that repository (so `.github/workflows/pipeline.yml` sits at the repo root) and push.
3. In GitHub → **Settings → Environments**, create `production` and add yourself as **required reviewer**.
4. Open the **Actions** tab and watch the run.

👀 Jobs: `test` → `build-scan` → `deploy-test-env` → `release-record`. The last job **waits for your approval**: that is the human release gate. After approval, download the `release-record` artifact.

▶ **Do (break the pipeline on purpose, one at a time):**
1. Make a unit test fail → the pipeline stops at `test`; nothing is built.
2. Change "24 hours" in the SOP again → the **quality gate** stops it.
3. In `smoke_test.py`, expect `SOP-QA-015` instead of `SOP-QA-012` → `deploy-test-env` fails and the **rollback step** runs.

🧠 **Think:** Trivy fails the build on CRITICAL vulnerabilities only. Who decides that threshold, and what is the procedure when a CRITICAL is found in a base image the night before a release?

## Step 7: Release checklist (10 min)

▶ **Do:** complete `templates/release_checklist.md` with evidence from your pipeline run.

---

## ✅ Self-check

💻 `python check_lab.py` should end with `14/14 checks passed`. It covers Steps 1–3 and validates the structure of the deployment files.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `kind load` image not found | Build first; tag in `deployment.yaml` must match exactly |
| Pods `ImagePullBackOff` | `imagePullPolicy: IfNotPresent` and `kind load docker-image` the exact tag |
| Pods `CrashLoopBackOff` | `kubectl -n sop-assistant logs deploy/sop-assistant` |
| Pods never `READY` | `/ready` fails: are the SOPs in the image? `docker run --rm sop-assistant:1.0.0 ls data/sops` |
| Port 8080 not answering | The kind cluster must be created **with** `k8s/kind-config.yaml` (port mapping); or `kubectl -n sop-assistant port-forward svc/sop-assistant 8080:80` |
| Real answers in Kubernetes | The ConfigMap uses `mock`. For a real model set `LLM_PROVIDER=openai`, `LLM_BASE_URL`, and create the secret: `kubectl -n sop-assistant create secret generic llm-credentials --from-literal=api_key=...` (never commit it) |
| Trivy fails on the base image | Rebuild to pull the latest `python:3.12-slim`; if still failing, document and decide with QA/security |

## 🚀 Stretch goals

1. **Observability:** add Prometheus + Grafana (kube-prometheus-stack via Helm) and chart `sop_assistant_latency_ms`.
2. **GitOps:** install Argo CD in kind and let it sync `k8s/` from your repo instead of `kubectl apply` in CI.
3. **Signed images and SBOM:** add `syft` (SBOM) and `cosign` (signature) to `build-scan`; attach both to the release record.
4. **Canary:** run 1.0.0 and 1.0.1 side by side with different labels and shift traffic gradually.

## How you are assessed

| Criterion | Evidence |
|---|---|
| Production readiness | Endpoints, config, logs, metrics explained |
| Test strategy | Three test layers; quality gate shown to stop a bad change |
| Deployment and rollback | kind deployment, failed smoke test, successful rollback |
| Pipeline and compliance | Green pipeline with approval gate and release record; completed checklist |
