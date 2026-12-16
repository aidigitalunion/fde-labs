"""Self-check: python check_lab.py   (runs offline with the mock LLM; set CHECK_PROVIDER=ollama to use your model)"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.checker import check, done, run  # noqa: E402

H = Path(__file__).parent
run(["python", "make_pdf.py"], H)
check((H / "data/rfp_meerhoven_citizen_services.pdf").exists(), "sample RFP PDF exists")
run(["python", "rfp_analyser.py"], H)
a = json.loads((H / "output/rfp_analysis.json").read_text(encoding="utf-8"))
check(all(k in a for k in ["explicit_requirements", "stakeholders", "risks", "hidden_needs"]), "analysis has all sections")
check((H / "output/rfp_brief.md").exists(), "brief written")
run(["python", "role_decoder.py", "extract"], H)
check((H / "output/role_matrix.md").exists(), "role matrix written")
run(["python", "role_decoder.py", "gaps"], H)
check("top-3" in (H / "output/my_gap_report.md").read_text(encoding="utf-8"), "gap report written")
done()
