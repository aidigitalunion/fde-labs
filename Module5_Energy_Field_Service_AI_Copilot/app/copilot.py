"""The copilot: retrieve manual context → ask the LLM for a Diagnosis (JSON) → validate with Pydantic → retry → fallback."""
from __future__ import annotations

import json
import logging
import sys
import time
import uuid
from pathlib import Path

from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import llm  # noqa: E402

from . import knowledge
from .models import Cause, DiagnoseRequest, DiagnoseResponse, Diagnosis

log = logging.getLogger("copilot")
logging.basicConfig(level=logging.INFO, format="%(message)s")

SYSTEM = """You are a field-service diagnostic assistant for energy equipment technicians.
Use ONLY the manual extracts provided. Do not invent error codes, part numbers or procedures.
Order causes from most to least likely. Each cause must cite its evidence (manual section or symptom).
Set escalate_to_specialist=true whenever the manual's escalation rules apply or the technician level is insufficient.
Return ONLY JSON matching this schema:
""" + json.dumps(Diagnosis.model_json_schema())


def diagnose(req: DiagnoseRequest, max_attempts: int = 2) -> DiagnoseResponse:
    t0, trace_id = time.time(), uuid.uuid4().hex[:12]
    ctx, refs = knowledge.context(req.equipment, req.error_code, req.symptoms)
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": f"Equipment: {req.equipment}\nError code: {req.error_code or 'none'}\n"
                                            f"Technician level: {req.technician_level}\nSymptoms: {req.symptoms}\n\nMANUAL EXTRACTS:\n{ctx or 'none found'}"}]
    diagnosis, generated_by = None, "fallback"
    if ctx:
        for attempt in range(1, max_attempts + 1):
            try:
                r = llm.chat(messages, json_mode=True, temperature=0)
                diagnosis = Diagnosis.model_validate(llm.parse_json(r.text))
                generated_by = "llm"
                log.info(json.dumps({"trace_id": trace_id, "event": "llm_ok", "attempt": attempt, "latency_ms": r.latency_ms, **r.usage}))
                break
            except (ValidationError, ValueError) as e:
                log.info(json.dumps({"trace_id": trace_id, "event": "invalid_output", "attempt": attempt, "error": str(e)[:200]}))
                messages += [{"role": "assistant", "content": r.text if 'r' in locals() else ""},
                             {"role": "user", "content": f"Your JSON was invalid: {str(e)[:300]}. Return corrected JSON only."}]
            except llm.LLMError as e:
                log.info(json.dumps({"trace_id": trace_id, "event": "llm_unavailable", "error": str(e)[:200]}))
                break
    if diagnosis is None:
        diagnosis = fallback(req)
    # Safety-critical rule enforced in CODE, not left to the model: manual escalation rules always win.
    rule = knowledge.escalation_rule(req.equipment, req.error_code)
    if rule and not diagnosis.escalate_to_specialist:
        diagnosis.escalate_to_specialist, diagnosis.escalation_reason = True, f"Manual rule: {rule}"
        log.info(json.dumps({"trace_id": trace_id, "event": "escalation_enforced_by_rule"}))
    return DiagnoseResponse(diagnosis=diagnosis, safety_warnings=knowledge.safety(req.equipment), manual_sources=refs,
                            generated_by=generated_by, trace_id=trace_id, latency_ms=round((time.time() - t0) * 1000, 1))


def fallback(req: DiagnoseRequest) -> Diagnosis:
    """Graceful degradation: deterministic answer from the error-code table when the LLM fails or is unavailable."""
    hit = knowledge.lookup(req.equipment, req.error_code)
    if hit:
        causes = [Cause(cause=c.strip(), likelihood="medium", evidence=f"manual error-code table {req.error_code}") for c in hit["causes"].split(";")][:5]
        return Diagnosis(summary=f"{req.error_code}: {hit['meaning']} (from the manual table; AI unavailable)", likely_causes=causes,
                         checks_to_perform=[c.strip() for c in hit["checks"].split(";")], escalate_to_specialist=False)
    return Diagnosis(summary="No matching manual information. Escalate to the service desk.",
                     likely_causes=[Cause(cause="Unknown", likelihood="low", evidence="no manual match")],
                     checks_to_perform=["Contact the service desk with equipment model, error code and photos"],
                     escalate_to_specialist=True, escalation_reason="No manual information found")


# ---- offline mock: builds a valid Diagnosis from the manual extract so the API works without a model
def _mock(messages, tools, json_mode):
    u = messages[1]["content"] if len(messages) > 1 else ""
    if "MANUAL EXTRACTS" not in u:
        return None
    import re
    causes = re.search(r"Likely causes: (.+?)\. Checks: (.+?)\.", u)
    cs = [c.strip() for c in causes.group(1).split(";")] if causes else ["See manual sections"]
    ck = [c.strip() for c in causes.group(2).split(";")] if causes else ["Inspect the unit"]
    esc = False  # the mock never escalates: the code-level rule must do it
    d = {"summary": "Mock diagnosis based on the manual extract.", "escalate_to_specialist": esc,
         "likely_causes": [{"cause": c, "likelihood": "high" if i == 0 else "medium", "evidence": "manual error-code table"} for i, c in enumerate(cs[:3])],
         "checks_to_perform": ck, "parts_possibly_needed": [], "escalation_reason": "manual escalation rule" if esc else None}
    return llm.LLMResponse(json.dumps(d), [], {"input_tokens": len(u) // 4, "output_tokens": 120}, "mock")


if llm.PROVIDER == "mock":
    llm.MOCK_HANDLERS.append(_mock)
