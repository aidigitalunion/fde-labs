"""Field-service copilot API.   Run:  uvicorn app.main:app --reload   → http://localhost:8000/docs"""
from __future__ import annotations

import json
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException

from . import knowledge
from .copilot import diagnose
from .models import DiagnoseRequest, DiagnoseResponse, Feedback

app = FastAPI(title="Energy Field-Service AI Copilot", version="0.1.0",
              description="Digital Union AI Academy · FDE Module 5 lab — synthetic manuals only")
FEEDBACK = Path(__file__).resolve().parents[1] / "feedback.jsonl"


@app.get("/health")
def health():
    return {"status": "ok", "equipment": knowledge.equipment_list()}


@app.post("/diagnose", response_model=DiagnoseResponse)
def post_diagnose(req: DiagnoseRequest):
    if req.equipment not in knowledge.equipment_list():
        raise HTTPException(404, f"Unknown equipment '{req.equipment}'. Known: {knowledge.equipment_list()}")
    return diagnose(req)


@app.post("/feedback")
def post_feedback(fb: Feedback):
    with open(FEEDBACK, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": time.time(), **fb.model_dump()}) + "\n")
    return {"status": "recorded"}
