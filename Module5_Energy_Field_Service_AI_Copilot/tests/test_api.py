from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_lists_equipment():
    r = client.get("/health")
    assert r.status_code == 200 and {"SX10", "HP8", "T250"} <= set(r.json()["equipment"])


def test_diagnose_returns_structured_answer_with_safety():
    r = client.post("/diagnose", json={"equipment": "sx10", "error_code": "e204", "symptoms": "Trips after rain every morning"})
    assert r.status_code == 200
    d = r.json()
    assert d["diagnosis"]["likely_causes"], "at least one cause"
    assert any("DC" in w for w in d["safety_warnings"]), "safety warnings come from the manual"
    assert any("E204" in s for s in d["manual_sources"])


def test_unknown_equipment_is_404():
    assert client.post("/diagnose", json={"equipment": "XYZ", "symptoms": "no power at all"}).status_code == 404


def test_invalid_request_is_422():
    assert client.post("/diagnose", json={"equipment": "SX10", "symptoms": "x"}).status_code == 422


def test_buchholz_alarm_always_escalates():
    d = client.post("/diagnose", json={"equipment": "T250", "error_code": "T07", "symptoms": "Buchholz alarm after storm"}).json()
    assert d["diagnosis"]["escalate_to_specialist"] is True


def test_fallback_when_llm_output_invalid(monkeypatch):
    from app import copilot
    from common import llm
    monkeypatch.setattr(llm, "chat", lambda *a, **k: llm.LLMResponse("not json at all"))
    d = copilot.diagnose(copilot.DiagnoseRequest(equipment="HP8", error_code="H05", symptoms="high pressure trip in winter"))
    assert d.generated_by == "fallback" and d.diagnosis.likely_causes


def test_feedback_recorded():
    assert client.post("/feedback", json={"trace_id": "abc", "helpful": True}).json()["status"] == "recorded"
