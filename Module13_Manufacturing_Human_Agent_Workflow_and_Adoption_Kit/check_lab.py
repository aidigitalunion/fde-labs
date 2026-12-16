"""Self-check: python check_lab.py   (offline with the mock LLM)"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.checker import check, done, run  # noqa: E402

H = Path(__file__).parent
(H / "output" / "workflow.db").unlink(missing_ok=True)
run(["python", "data/generate_usage.py"], H)
p = run(["python", "agent_drafter.py"], H)
check("WO-1003" in p.stdout and "L1_human_decides" in p.stdout.split("WO-1003")[1].split("\n")[0] and "hydraulic leak" in p.stdout,
      "hydraulic leak forced to L1 (human decides) by the code safety override")
check("WO-1004" in p.stdout and "L3_auto_with_audit" in p.stdout and "status=released" in p.stdout, "routine preventive task auto-released with audit")
p = run(["python", "review.py", "decide", "WO-1003", "approve", "--by", "E07"], H)
check("safety" in p.stdout, "safety job cannot be released without the safety check")
p = run(["python", "review.py", "decide", "WO-1003", "approve", "--by", "E07", "--safety-checked"], H)
check(p.stdout.strip() == "ok", "released after explicit safety confirmation")
p = run(["python", "review.py", "decide", "WO-1005", "reject", "--by", "E07"], H)
check("needs a reason" in p.stdout, "a rejection requires a reason (feedback loop)")
try:
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(H / "review_app.py"), default_timeout=60).run()
    n = len(at.expander)
    at.button[0].click().run()
    blocked = len(at.expander) == n                      # first item is safety-related: no release without the checkbox
    at.checkbox[0].check().run()
    at.button[0].click().run()
    check(not at.exception and blocked and len(at.expander) == n - 1, "Streamlit review app: safety item released only after the LOTO checkbox")
except ImportError:
    check(False, "streamlit installed")
run(["python", "adoption_analytics.py"], H)


def rows(name):
    with open(H / "output" / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


shift = rows("02_adoption_by_shift")
check(shift[0]["shift"] == "night" and float(shift[0]["adoption_rate"]) < 0.5, "analytics: night shift is the adoption laggard")
line = rows("03_rejections_by_line")
check(line[0]["line"] == "L3" and line[0]["top_reason"] == "wrong machine/asset", "analytics: line L3 rejections caused by wrong asset mapping")
wk = rows("01_adoption_by_week")
check(float(wk[-1]["adoption_rate"]) > float(wk[0]["adoption_rate"]) + 0.2, "analytics: adoption grows over the 8 weeks")
check(all(not (r["autonomy_level"] not in ("L0_manual", "L1_human_decides") and r["safety_related"] == "True") for r in rows("07_safety_autonomy_check")),
      "governance: no safety-related work order handled above L1")
done()
