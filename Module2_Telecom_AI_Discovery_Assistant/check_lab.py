"""Self-check: python check_lab.py   (offline with the mock LLM)"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.checker import check, done, run  # noqa: E402

H = Path(__file__).parent
run(["python", "data/generate_data.py"], H)
run(["python", "process_mining.py"], H)
rep = (H / "output/process_report.md").read_text(encoding="utf-8")
check("Transferred at least once" in rep and "Cases: **800**" in rep, "process report computed for 800 cases")
check((H / "output/process_map.mmd").read_text().startswith("flowchart"), "Mermaid process map written")
run(["python", "process_mining.py", "--category", "billing dispute"], H)
run(["python", "interview_extractor.py"], H)
check(len(json.loads((H / "output/pain_points.json").read_text(encoding="utf-8"))) > 0, "pain points extracted")
run(["python", "opportunity_synthesis.py"], H)
check((H / "output/opportunities.md").exists(), "opportunities written")
run(["python", "process_mining.py"], H)  # leave the full report in place
done()
