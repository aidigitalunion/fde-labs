"""Self-check: python check_lab.py   (offline: mock LLM, local uvicorn; Docker/Kubernetes steps are checked for valid files only)"""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.checker import check, done, run  # noqa: E402

H = Path(__file__).parent
p = run(["python", "-m", "pytest", "-q", "tests/test_api.py"], H)
check("8 passed" in p.stdout, "unit + API tests pass (8)")
p = run(["python", "-m", "pytest", "-q", "-s", "tests/test_eval_gate.py"], H)
check('"fact_recall": 1.0' in p.stdout, "quality gate passes on the golden questions")

port = 18811
with socket.socket() as s:
    free = s.connect_ex(("127.0.0.1", port)) != 0
srv = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(port)], cwd=H,
                       env={**os.environ, "LLM_PROVIDER": "mock", "APP_VERSION": "1.0.0"}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(3)
    p = run(["python", "scripts/smoke_test.py", f"http://127.0.0.1:{port}", "--expect-version", "1.0.0"], H)
    check(free and "SMOKE TEST PASSED" in p.stdout, "service runs under uvicorn and passes the post-deploy smoke test")
    p = run(["python", "scripts/smoke_test.py", f"http://127.0.0.1:{port}", "--expect-version", "9.9.9"], H, expect_code=1)
    check("roll back" in p.stdout, "smoke test fails (exit 1) on a version mismatch → rollback trigger")
finally:
    srv.terminate()

run(["python", "scripts/release_record.py", "--version", "1.0.0", "--image", "sop-assistant:1.0.0"], H)
rec = (H / "output/release_record_1.0.0.md").read_text(encoding="utf-8")
check("SOP-QA-012_Deviation_Handling.md" in rec and "passed" in rec, "release record with test results and SOP hashes")
docs = [d for f in sorted((H / "k8s").glob("*.yaml")) for d in yaml.safe_load_all(f.read_text())]
kinds = sorted(d["kind"] for d in docs)
check(kinds == ["Cluster", "ConfigMap", "Deployment", "HorizontalPodAutoscaler", "Namespace", "Service"], "Kubernetes manifests are valid YAML")
dep = next(d for d in docs if d["kind"] == "Deployment")["spec"]["template"]["spec"]
check(dep["securityContext"]["runAsNonRoot"] and dep["containers"][0]["readinessProbe"]["httpGet"]["path"] == "/ready", "Deployment: non-root, readiness probe on /ready")
wf = yaml.safe_load((H / ".github/workflows/pipeline.yml").read_text())
check(list(wf["jobs"]) == ["test", "build-scan", "deploy-test-env", "release-record"], "CI/CD workflow has the 4 pipeline stages")
df = (H / "Dockerfile").read_text()
check("USER 10001" in df and "HEALTHCHECK" in df and df.count("FROM ") == 2, "Dockerfile: multi-stage, non-root, healthcheck")
done()
