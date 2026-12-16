"""Pydantic models = the contract between the API, the UI and the LLM. Structured output is validated against these."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class DiagnoseRequest(BaseModel):
    equipment: str = Field(..., examples=["SX10"], description="Equipment model, e.g. SX10, HP8, T250")
    error_code: str | None = Field(None, examples=["E204"])
    symptoms: str = Field(..., min_length=5, examples=["Inverter trips every morning after rain"])
    technician_level: Literal["junior", "senior", "specialist"] = "junior"

    @field_validator("equipment", "error_code")
    @classmethod
    def upper(cls, v):
        return v.strip().upper() if isinstance(v, str) and v.strip() else None


class Cause(BaseModel):
    cause: str
    likelihood: Literal["high", "medium", "low"]
    evidence: str = Field(..., description="manual section or symptom that supports this cause")


class Diagnosis(BaseModel):
    summary: str = Field(..., max_length=400)
    likely_causes: list[Cause] = Field(..., min_length=1, max_length=5)
    checks_to_perform: list[str] = Field(..., min_length=1)
    parts_possibly_needed: list[str] = []
    escalate_to_specialist: bool
    escalation_reason: str | None = None


class DiagnoseResponse(BaseModel):
    diagnosis: Diagnosis
    safety_warnings: list[str]          # ALWAYS from the manual, never generated
    manual_sources: list[str]
    generated_by: str                   # "llm" or "fallback"
    trace_id: str
    latency_ms: float


class Feedback(BaseModel):
    trace_id: str
    helpful: bool
    comment: str | None = None
