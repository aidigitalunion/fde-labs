"""Self-check: python check_lab.py   (offline with the mock LLM)"""
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.checker import check, done, run  # noqa: E402

H = Path(__file__).parent
p = run(["python", "-m", "pytest"], H)
check("7 passed" in p.stdout, "7 core API tests pass")
env = {**os.environ, "LLM_PROVIDER": "mock"}
srv = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", "18765"], cwd=H, env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(30):
        try:
            urllib.request.urlopen("http://127.0.0.1:18765/health", timeout=1); break
        except Exception:
            time.sleep(0.5)
    req = urllib.request.Request("http://127.0.0.1:18765/diagnose", method="POST", headers={"Content-Type": "application/json"},
                                 data=json.dumps({"equipment": "HP8", "error_code": "L03", "symptoms": "low pressure alarm, unit stops"}).encode())
    d = json.loads(urllib.request.urlopen(req, timeout=30).read())
    check(d["diagnosis"]["escalate_to_specialist"], "live API: refrigerant fault L03 escalates (rule enforced in code)")
    try:
        from streamlit.testing.v1 import AppTest
        os.environ["COPILOT_API"] = "http://127.0.0.1:18765"
        at = AppTest.from_file(str(H / "ui.py"), default_timeout=60).run()
        check(not at.exception and not at.error, "Streamlit UI loads and reaches the API")
    except ImportError:
        check(False, "streamlit installed")
finally:
    srv.terminate()
(H / "feedback.jsonl").unlink(missing_ok=True)
done()
