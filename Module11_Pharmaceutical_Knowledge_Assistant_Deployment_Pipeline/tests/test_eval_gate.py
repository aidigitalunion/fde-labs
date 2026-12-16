"""Quality gate — the pipeline stops if answer quality drops below the agreed thresholds.

Offline (default) this checks retrieval + citations with the mock model.
Against a real model:  EVAL_PROVIDER=ollama pytest tests/test_eval_gate.py -s
"""
import importlib
import json
import os
from pathlib import Path

import pytest

GOLDEN = [json.loads(line) for line in (Path(__file__).resolve().parents[1] / "data" / "golden_questions.jsonl").read_text(encoding="utf-8").splitlines()]
MIN_CITATION_ACCURACY = 0.9
MIN_FACT_RECALL = 0.8
MIN_REFUSAL_ACCURACY = 1.0


@pytest.fixture(scope="module")
def client():
    if os.getenv("EVAL_PROVIDER"):
        os.environ["LLM_PROVIDER"] = os.environ["EVAL_PROVIDER"]
    import app.llm
    import app.main
    importlib.reload(app.llm)
    importlib.reload(app.main)
    from fastapi.testclient import TestClient
    return TestClient(app.main.app)


def test_quality_gate(client):
    cite = facts = refusal = n_ans = n_ref = 0
    for g in GOLDEN:
        r = client.post("/ask", json={"question": g["q"]}).json()
        if g["sop"] is None:
            n_ref += 1
            refusal += r["refused"]
        else:
            n_ans += 1
            cite += bool(r["citations"]) and r["citations"][0]["sop_id"] == g["sop"]
            facts += all(f.lower() in r["answer"].lower() for f in g["facts"])
    scores = {"citation_accuracy": cite / n_ans, "fact_recall": facts / n_ans, "refusal_accuracy": refusal / n_ref}
    print("\nQUALITY GATE", json.dumps(scores))
    Path("output").mkdir(exist_ok=True)
    Path("output/eval_scores.json").write_text(json.dumps(scores, indent=2))
    assert scores["citation_accuracy"] >= MIN_CITATION_ACCURACY
    assert scores["fact_recall"] >= MIN_FACT_RECALL
    assert scores["refusal_accuracy"] >= MIN_REFUSAL_ACCURACY
