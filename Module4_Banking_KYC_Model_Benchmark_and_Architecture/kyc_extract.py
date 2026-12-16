"""Shared KYC extraction, validation and scoring logic (used by benchmark.py and router.py)."""
from __future__ import annotations

import json
import re
import sys
import zlib
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[0]))
from common import llm  # noqa: E402

FIELDS = ["full_name", "date_of_birth", "nationality", "document_type", "document_number", "city",
          "country_of_residence", "occupation", "source_of_funds", "is_pep"]
SCHEMA = {"full_name": "string", "date_of_birth": "YYYY-MM-DD", "nationality": "country name in English",
          "document_type": "passport | national identity card | residence permit", "document_number": "string",
          "city": "string", "country_of_residence": "string", "occupation": "string", "source_of_funds": "string", "is_pep": True}
SYSTEM = ("You extract KYC data for a bank. Return only JSON. Use exactly the keys requested. "
          "Normalise dates to YYYY-MM-DD. is_pep is true only if the document says the person IS politically exposed. "
          "If a value is missing, use null. Never guess.")


def load_cases() -> list[dict]:
    return [json.loads(l) for l in (HERE / "data" / "kyc_cases.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]


def extract(text: str, model: str) -> tuple[dict | None, dict]:
    """Returns (parsed fields or None if invalid JSON, telemetry)."""
    prompt = f"Extract the KYC fields from this document.\n\nDOCUMENT:\n{text}\n\nReturn JSON with exactly this shape:\n{json.dumps(SCHEMA)}"
    r = llm.chat([{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}], model=model, json_mode=True)
    tele = {"latency_ms": r.latency_ms, "input_tokens": r.usage.get("input_tokens", 0), "output_tokens": r.usage.get("output_tokens", 0)}
    try:
        return llm.parse_json(r.text), tele
    except ValueError:
        return None, tele


def validate(out: dict | None) -> list[str]:
    """Cheap deterministic checks — the basis for confidence-based routing."""
    if out is None:
        return ["invalid_json"]
    problems = [f"missing:{f}" for f in FIELDS if out.get(f) in (None, "")]
    dob = str(out.get("date_of_birth") or "")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", dob):
        problems.append("bad_date_format")
    else:
        try:
            y = date.fromisoformat(dob).year
            if not 1900 < y < 2010:
                problems.append("implausible_date")
        except ValueError:
            problems.append("bad_date")
    if not isinstance(out.get("is_pep"), bool):
        problems.append("is_pep_not_boolean")
    return problems


def norm(v):
    if isinstance(v, bool) or v is None:
        return v
    return re.sub(r"\s+", " ", str(v)).strip().lower()


def score(out: dict | None, gold: dict) -> dict:
    if out is None:
        return {"field_accuracy": 0.0, "exact_match": False, "pep_correct": False}
    hits = {f: norm(out.get(f)) == norm(gold[f]) for f in FIELDS}
    return {"field_accuracy": sum(hits.values()) / len(FIELDS), "exact_match": all(hits.values()),
            "pep_correct": hits["is_pep"], "wrong_fields": [f for f, h in hits.items() if not h]}


# ------------------------------------------------------------------ offline mock: a rule-based "model" with
# deliberate model-dependent mistakes, so the benchmark is meaningful without a real LLM.
def _mock_handler(messages, tools, json_mode):
    user = messages[-1]["content"]
    if "Extract the KYC fields" not in user:
        return None
    doc = user.split("DOCUMENT:\n", 1)[1].split("\n\nReturn JSON", 1)[0]
    g = lambda rx: (re.search(rx, doc).group(1).strip() if re.search(rx, doc) else None)
    raw = g(r"Date of birth: (.+)")
    iso = None
    months = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]
    if raw:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw): iso = raw
        elif m := re.fullmatch(r"(\d{2})[/.](\d{2})[/.](\d{4})", raw): iso = f"{m[3]}-{m[2]}-{m[1]}"
        elif m := re.fullmatch(r"(\d{1,2}) (\w+) (\d{4})", raw): iso = f"{m[3]}-{months.index(m[2].lower()) + 1:02d}-{int(m[1]):02d}"
    addr = g(r"Residential address: (.+)") or ""
    parts = [p.strip() for p in addr.split(",")]
    out = {"full_name": g(r"Full name: (.+)"), "date_of_birth": iso, "nationality": g(r"Nationality: (.+)"),
           "document_type": g(r"Identity document: ([^,]+)"), "document_number": g(r"number (\w+)"),
           "city": re.sub(r"^\d+\s*", "", parts[1]) if len(parts) > 1 else None, "country_of_residence": parts[-1] if parts else None,
           "occupation": g(r"Occupation: (.+)"), "source_of_funds": g(r"source of funds: (.+)"),
           "is_pep": "IS a politically exposed" in doc}
    seed = zlib.crc32((doc + _mock_handler.model).encode())
    small = any(s in _mock_handler.model for s in ("3b", "1b", "mini", "small"))
    if seed % 100 < (35 if small else 8):     # sometimes keep the date un-normalised
        out["date_of_birth"] = raw
    if seed % 97 < (12 if small else 3):      # sometimes miss PEP
        out["is_pep"] = not out["is_pep"]
    if seed % 89 < (8 if small else 1):       # occasionally broken JSON
        return llm.LLMResponse("{'full_name': broken", [], {"input_tokens": len(user) // 4, "output_tokens": 40}, _mock_handler.model)
    return llm.LLMResponse(json.dumps(out), [], {"input_tokens": len(user) // 4, "output_tokens": 90}, _mock_handler.model)


_mock_handler.model = ""


def use_model_for_mock(model: str):
    _mock_handler.model = model


if llm.PROVIDER == "mock":
    llm.MOCK_HANDLERS.append(_mock_handler)
