"""Self-check: python check_lab.py   (offline with the mock LLM and mock embeddings)"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.checker import check, done, run  # noqa: E402

os.environ["LLM_PROVIDER"] = os.environ.get("CHECK_PROVIDER", "mock")

H = Path(__file__).parent
run(["python", "data/generate_corpus.py"], H)
p = run(["python", "rag.py", "ingest", "--chunking", "structure"], H)
check("G04_v5-0_all.pdf" in p.stdout and "3 sections" in p.stdout, "PDF guidelines parsed into sections")
p = run(["python", "rag.py", "ask", "When are observations recorded during a blood transfusion?", "--role", "nurse"], H)
check("15 minutes" in p.stdout and "G01 v3.0" in p.stdout, "answers from the CURRENT version with a citation")
p = run(["python", "rag.py", "ask", "Who approves restricted antimicrobials?", "--role", "nurse"], H)
check("could not find" in p.stdout, "access control: nurse cannot see the pharmacist-only guideline")
p = run(["python", "rag.py", "search", "falls risk assessment within hours", "--site", "Ghent"], H)
check("3.4-GH" in p.stdout and "v3.4 " not in p.stdout, "site filter: Ghent sees only the Ghent falls protocol")
run(["python", "evaluate.py", "--grid"], H)
run(["python", "evaluate.py"], H)
check("Recall@5" in (H / "output/eval_report.md").read_text(encoding="utf-8"), "evaluation report written")
try:
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(H / "app.py"), default_timeout=60).run()
    at.button[0].click().run()
    check(not at.exception and any("Answer" in m.value for m in at.markdown), "Streamlit app answers a question")
except ImportError:
    check(False, "streamlit installed")
done()
