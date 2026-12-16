"""Self-check: python check_lab.py   (offline with the mock LLM)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.checker import check, done, run  # noqa: E402

H = Path(__file__).parent
p = run(["python", "scorer_cli.py"], H)
check("Quick win" in p.stdout, "ranking computed with quadrants")
run(["python", "scorer_cli.py", "--value", "0.5", "--feasibility", "0.5", "--complexity", "0", "--risk", "0"], H)
p = run(["python", "scorer_cli.py", "--value", "0.9"], H, expect_code=1)
check("must sum to 1.0" in p.stderr, "bad weights are rejected")
run(["python", "scorer_cli.py"], H)
run(["python", "business_case.py", "--mvp", "UC02", "--wave2", "UC01,UC04", "--wave3", "UC03"], H)
check("12-month roadmap" in (H / "output/business_case.md").read_text(encoding="utf-8"), "business case written")
try:
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(H / "app.py"), default_timeout=60).run()
    check(not at.exception, "Streamlit app renders without errors", str(at.exception))
except ImportError:
    check(False, "streamlit installed")
done()
