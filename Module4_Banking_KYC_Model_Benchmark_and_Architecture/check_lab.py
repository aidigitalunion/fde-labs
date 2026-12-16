"""Self-check: python check_lab.py   (offline with the mock LLM)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.checker import check, done, run  # noqa: E402

H = Path(__file__).parent
(H / "output/benchmark_runs.csv").unlink(missing_ok=True)
run(["python", "data/generate_kyc.py"], H)
run(["python", "benchmark.py", "--n", "40"], H)
sc = (H / "output/model_scorecard.md").read_text(encoding="utf-8")
check(sc.count("| mock |") == 3, "scorecard compares 3 models")
run(["python", "benchmark.py", "--report"], H)
run(["python", "router.py", "--n", "20"], H)
check("Escalation rate" in (H / "output/routing_report.md").read_text(encoding="utf-8"), "routing report written")
done()
