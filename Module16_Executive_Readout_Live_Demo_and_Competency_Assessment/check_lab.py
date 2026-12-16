"""Self-check: python check_lab.py   (offline with the mock LLM; uses the Module 15 capstone)"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.checker import check, done, run  # noqa: E402

H = Path(__file__).parent
run(["python", "readout/build_readout.py", "--scores", "data/sample_scorecards.csv"], H)
try:
    from pptx import Presentation
    prs = Presentation(H / "output/executive_readout.pptx")
    notes = all(s.has_notes_slide and s.notes_slide.notes_text_frame.text.strip() for s in prs.slides)
    alltext = " ".join(sh.text_frame.text for s in prs.slides for sh in s.shapes if sh.has_text_frame)
    check(len(prs.slides) == 9 and notes and "570 h" in alltext and "92%" in alltext, "readout deck: 9 slides, speaker notes, numbers from the scorecard")
except ImportError:
    check(False, "python-pptx installed")
p = run(["python", "demo/preflight.py", "--prompt", "instructor/system_v2.txt"], H, timeout=900)
check("DEMO GO" in p.stdout, "demo pre-flight passes (capstone + fallback + gates)")
p = run(["python", "qa/qa_drill.py", "--answers", "data/example_qa_answers.yaml"], H)
r = json.loads((H / "output/qa_drill_results.json").read_text())
check(r[0]["coverage"] == 1.0 and r[1]["coverage"] == 0 and r[1]["clarity"] < r[0]["clarity"], "Q&A drill scores a strong and a weak answer differently")
p = run(["python", "assessment/take_quiz.py", "--name", "Example Student", "--answers", "data/example_student_answers.txt"], H)
check("18/20" in p.stdout and "PASS" in p.stdout, "knowledge quiz auto-grades (example 18/20)")
p = run(["python", "assessment/score_assessment.py", "--name", "Example Student", "--self", "data/example_self.csv", "--peers", "data/example_peers.csv",
         "--assessor", "data/example_assessor.csv", "--baseline", "data/example_module1_baseline.csv", "--quiz", "output/quiz_Example_Student.json"], H)
check("NOT YET" in p.stdout and "Security, privacy & AI governance | 2.0" in p.stdout and "over-rates self" in p.stdout,
      "competency report: weighted scores, growth, blind spots, readiness and development plan")
check((H / "output/competency_radar_Example_Student.png").exists(), "radar chart drawn")
done()
