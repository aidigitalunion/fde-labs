"""Self-check: python check_lab.py   (offline with the mock LLM)"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.checker import check, done, run  # noqa: E402

H = Path(__file__).parent
run(["python", "data/generate_pilot.py"], H)
p = run(["python", "value_model.py"], H)
v = json.loads((H / "output/value_numbers.json").read_text())
e = v["effects"]
check(-0.0060 < e["stockout_rate"] < -0.0040 and -3.5 < e["ordering_hours"] < -2.5, "diff-in-diff recovers the true effects (≈ −0.5 pts stock-outs, ≈ −3 h)")
nb = v["npv_by_method"]
check(nb["naive_pilot_vs_control"] > 2 * nb["diff_in_diff"] and nb["naive_before_after"] < 0 < nb["diff_in_diff"],
      "naive methods mislead: selection bias inflates NPV, the season makes before/after negative")
check(0.5e6 < v["npv"] < 1.5e6 and v["payback_months"] == 24, "business case: NPV ≈ €1.0 M, payback 24 months")
check("Sensitivity" in (H / "output/value_report.md").read_text(encoding="utf-8"), "value report with sensitivity table")
p = run(["python", "exec_summary.py"], H)
check("25,000" in p.stdout and "NOT in the value model" in p.stdout, "fact-check catches the number the LLM invented")
try:
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(H / "dashboard.py"), default_timeout=60).run()
    npv = at.metric[0].value
    at.sidebar.selectbox[0].set_value("naive_pilot_vs_control").run()
    check(not at.exception and npv == "€0.97 M" and at.metric[0].value == "€2.88 M" and len(at.error) == 1,
          "dashboard runs; switching to a biased method changes NPV and shows a warning")
except ImportError:
    check(False, "streamlit installed")
done()
