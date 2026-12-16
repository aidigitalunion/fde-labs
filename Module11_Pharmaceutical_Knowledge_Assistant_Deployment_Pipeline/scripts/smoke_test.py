"""Post-deployment smoke test: run against ANY environment after a deploy. Exit code 1 = roll back.
  python scripts/smoke_test.py http://localhost:8000
  python scripts/smoke_test.py http://localhost:8080 --expect-version 1.0.1
"""
import argparse
import json
import sys
import time
import urllib.request


def get(url):
    with urllib.request.urlopen(url, timeout=10) as r:
        return r.status, json.loads(r.read())


def post(url, body):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.status, json.loads(r.read())


ap = argparse.ArgumentParser()
ap.add_argument("base_url")
ap.add_argument("--expect-version")
ap.add_argument("--wait", type=int, default=30, help="seconds to wait for /ready")
a = ap.parse_args()
base, ok = a.base_url.rstrip("/"), True
for _ in range(a.wait):
    try:
        if get(base + "/ready")[0] == 200:
            break
    except Exception:  # noqa: BLE001
        time.sleep(1)
checks = []
try:
    checks.append(("health", get(base + "/health")[1].get("status") == "ok"))
    v = get(base + "/version")[1]
    checks.append((f"version {v['version']} ({v['git_sha']})", a.expect_version in (None, v["version"])))
    s, r = post(base + "/ask", {"question": "Within how many hours must a deviation be recorded?"})
    checks.append(("answer cites SOP-QA-012", s == 200 and r["citations"] and r["citations"][0]["sop_id"] == "SOP-QA-012"))
    s, r = post(base + "/ask", {"question": "Who won the football match yesterday?"})
    checks.append(("out-of-scope question refused", r["refused"]))
except Exception as e:  # noqa: BLE001
    checks.append((f"service reachable: {e}", False))
for name, passed in checks:
    print(("PASS " if passed else "FAIL ") + name)
    ok &= bool(passed)
print("SMOKE TEST " + ("PASSED" if ok else "FAILED — roll back"))
sys.exit(0 if ok else 1)
