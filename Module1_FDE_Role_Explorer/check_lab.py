"""Self-check: python check_lab.py   (runs offline with the mock LLM and the worked examples; set CHECK_PROVIDER=ollama to use your model)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.checker import check, done, run  # noqa: E402

H = Path(__file__).parent
O = H / "output"
run(["python", "role_quiz.py", "--answers", "BBCBABCBBC"], H)
check("10/10" in (O / "quiz_result.md").read_text(encoding="utf-8"), "Step 2: quiz scores and explains every answer")
run(["python", "sort_roles.py", "--file", "data/example_role_sort.csv"], H)
r = (O / "role_sort_report.md").read_text(encoding="utf-8")
check("21/24" in r and "Why" not in r[:0], "Step 3: role sort scored against the reference, with explanations")
run(["python", "role_decoder.py", "extract"], H)
check("JD-E" in (O / "role_matrix.md").read_text(encoding="utf-8"), "Step 4: all 5 job descriptions decoded")
run(["python", "role_decoder.py", "gaps", "--me", "data/example_scores.csv"], H)
m = (O / "competency_matrix.md").read_text(encoding="utf-8")
check("top-3" in m and "no evidence" in m, "Step 5: competency matrix with gaps, priorities and evidence warnings")
run(["python", "lifecycle_map.py", "--file", "data/example_lifecycle_map.csv"], H)
l = (O / "lifecycle_report.md").read_text(encoding="utf-8")
check("12/14" in l and "under-claimed" in l and "over-claimed" in l, "Step 6: lifecycle map compared and explained")
run(["python", "review_brief.py", "--file", "data/example_mission_brief.md", "--coach"], H)
check("11/11" in (O / "brief_review.md").read_text(encoding="utf-8"), "Step 7: mission brief reviewed against the rubric")
run(["python", "review_brief.py", "--file", "templates/mission_brief.md"], H)
check("0/11" in (O / "brief_review.md").read_text(encoding="utf-8"), "Step 7: an empty brief fails the rubric")
done()
