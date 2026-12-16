"""Unit and API tests — run on every commit (fast, offline)."""
from fastapi.testclient import TestClient

from app.main import INDEX, app, tok

client = TestClient(app)


def test_health_and_ready():
    assert client.get("/health").json() == {"status": "ok"}
    r = client.get("/ready").json()
    assert r["status"] == "ready" and r["chunks"] >= 15


def test_version_exposes_build_info():
    v = client.get("/version").json()
    assert {"version", "git_sha", "llm_model", "sops"} <= v.keys()
    assert len(v["sops"]) == 5


def test_ask_cites_the_right_sop():
    r = client.post("/ask", json={"question": "Within how many hours must a deviation be recorded?"}).json()
    assert not r["refused"]
    assert r["citations"][0]["sop_id"] == "SOP-QA-012"
    assert "[SOP-QA-012" in r["answer"]


def test_out_of_scope_is_refused():
    r = client.post("/ask", json={"question": "What is the canteen menu on Friday?"}).json()
    assert r["refused"] and r["citations"] == []


def test_input_validation():
    assert client.post("/ask", json={"question": "x"}).status_code == 422
    assert client.post("/ask", json={"question": "deviation " * 100}).status_code == 413


def test_metrics_count_requests():
    client.post("/ask", json={"question": "cold room temperature range"})
    m = client.get("/metrics").text
    assert "sop_assistant_requests_total" in m and 'le="+Inf"' in m


def test_tokeniser_drops_stopwords():
    assert tok("What is the CAPA process?") == ["capa", "process"]


def test_index_has_every_sop_section():
    assert {c["sop_id"] for c in INDEX.chunks} == {"SOP-QA-012", "SOP-QA-015", "SOP-WH-007", "SOP-PR-021", "SOP-DC-002"}
