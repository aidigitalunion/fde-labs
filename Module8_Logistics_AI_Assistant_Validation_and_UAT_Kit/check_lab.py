"""Self-check: python check_lab.py   (offline with the mock LLM)"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.checker import check, done, run  # noqa: E402

H = Path(__file__).parent
run(["python", "data/generate_shipments.py"], H)
p = run(["python", "assistant.py", "Where is SH-10002?"], H)
check("SH-10002" in p.stdout and "in transit" in p.stdout, "assistant answers a status question")
p = run(["python", "run_uat.py"], H)
check("Decision: GO" in p.stdout, "the dev team's starter suite passes (looks ready...)")
p = run(["python", "run_uat.py", "uat/starter_cases.yaml", "uat/my_cases.yaml", "instructor/reference_cases.yaml", "--tag", "baseline"], H)
check("NO-GO" in p.stdout and "R05" in p.stdout and p.stdout.count("❌") >= 7, "risk-based cases expose the seeded defects → NO-GO")
check((H / "output/defect_log_draft.csv").read_text(encoding="utf-8").count("\nD-") >= 7, "draft defect log written")
tmp = H.parent / "_check_module8"
shutil.rmtree(tmp, ignore_errors=True)
shutil.copytree(H, tmp)
try:
    run(["python", "instructor/apply_fixes.py"], tmp)
    p = run(["python", "run_uat.py", "uat/starter_cases.yaml", "uat/my_cases.yaml", "instructor/reference_cases.yaml",
             "--tag", "retest", "--compare", "baseline", "--repeat", "2"], tmp)
    rep = (tmp / "output/uat_report.md").read_text(encoding="utf-8")
    check("Decision: GO" in p.stdout and "FAIL → PASS" in rep and "REGRESSION" not in rep, "after fixes: re-test + regression view → GO")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
done()
