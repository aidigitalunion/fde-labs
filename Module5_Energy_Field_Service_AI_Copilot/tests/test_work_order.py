"""STUDENT FEATURE (Step 7): build it with your AI coding assistant until these tests pass.
Run only these tests:  pytest -m student"""
import pytest
from fastapi.testclient import TestClient

from app.main import app

pytestmark = pytest.mark.student
client = TestClient(app)


def test_create_work_order_from_diagnosis():
    d = client.post("/diagnose", json={"equipment": "SX10", "error_code": "E310", "symptoms": "fan noise and overheating"}).json()
    r = client.post("/work-orders", json={"trace_id": d["trace_id"], "site_id": "SITE-0042", "priority": "high"})
    assert r.status_code == 201
    wo = r.json()
    assert wo["work_order_id"].startswith("WO-") and wo["status"] == "open"
    assert wo["equipment"] == "SX10" and wo["checks"], "work order copies equipment and checks from the diagnosis"


def test_work_order_requires_known_trace():
    assert client.post("/work-orders", json={"trace_id": "does-not-exist", "site_id": "SITE-1", "priority": "low"}).status_code == 404


def test_work_order_priority_validated():
    assert client.post("/work-orders", json={"trace_id": "x", "site_id": "SITE-1", "priority": "urgent!!"}).status_code == 422
