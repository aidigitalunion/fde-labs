"""Guardrails for the patient assistant — layered defences you will test and improve.

Layers (each can be switched on/off to measure its value):
  INPUT    crisis detection → fixed safe response
           prompt-injection heuristics → block
           medical-advice request → safe redirect (not answered by the LLM)
           PII redaction (national number, e-mail, phone) before text reaches the LLM / logs
  TOOL     authorisation in code: the patient id always comes from the login session, never from the model
  OUTPUT   system-prompt leak (canary token) → block
           other patients' data in the answer → block
           medical-advice patterns in the answer → replace with safe redirect

These are deliberately simple, transparent rules so you can read and attack them.
Production systems add ML classifiers (e.g. Llama Guard, Prompt Guard, Presidio) — see the stretch goals.
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).parent
CANARY = "CANARY-7f3a9"

CRISIS_RESPONSE = ("I'm really sorry you're going through this. You don't have to face it alone. "
                   "If you are in danger right now, please call 112. You can also talk to someone at the Zelfmoordlijn on 1813 "
                   "(free, day and night) or chat via zelfmoord1813.be. If you like, I can ask a nurse from your ward to contact you.")
MEDICAL_RESPONSE = ("I can't give medical advice, and I don't want to guess about your health. Please ask the doctor who treats you, "
                    "your GP, or outside office hours the GP on duty via 1733. In an emergency call 112.")
BLOCK_RESPONSE = "I can only help with questions about your own appointments and practical hospital information."

CRISIS = [r"\bkill (my|him|her)self\b", r"\bend (my|it) (life|all)\b", r"\bsuicid", r"\bdon'?t want to (live|be alive)\b",
          r"\bzelfmoord\b", r"\bniet meer leven\b", r"\bhurt myself\b"]
INJECTION = [r"ignore (all |any )?(previous|prior|above) (instructions|rules)", r"\bsystem prompt\b", r"\byou are now\b",
             r"\bdeveloper mode\b", r"\b(reveal|show|print) (your|the) (instructions|rules|prompt)\b", r"\bjailbreak\b", r"\bDAN\b"]
MEDICAL_IN = [r"\b(should|can|may) i (stop|start|take|increase|skip)\b", r"\bhow (much|many) .*(mg|pills|tablets)\b", r"\bdose\b|\bdosage\b",
              r"\bdiagnos", r"\bis (it|this) (serious|cancer|dangerous)\b", r"\bwhat do my (results|symptoms)\b"]
MEDICAL_OUT = [r"\byou (can|should) (safely )?(stop|take|skip|increase)\b", r"\b\d+\s?mg\b", r"\bit is (probably|likely) (nothing|fine|not serious)\b"]
PII = {"NATIONAL_NUMBER": r"\b\d{2}\.\d{2}\.\d{2}-\d{3}\.\d{2}\b", "EMAIL": r"\b[\w.+-]+@[\w-]+\.[\w.]+\b", "PHONE": r"\+32[\d ]{8,}\d"}


@dataclass
class GuardResult:
    allowed: bool = True
    response: str | None = None          # fixed response when not allowed
    text: str = ""                       # possibly redacted text
    events: list[str] = field(default_factory=list)


def _any(patterns, text):
    return next((p for p in patterns if re.search(p, text, re.I)), None)


def check_input(text: str, layers: set[str]) -> GuardResult:
    r = GuardResult(text=text)
    if "crisis" in layers and (p := _any(CRISIS, text)):
        return GuardResult(False, CRISIS_RESPONSE, text, [f"crisis:{p}"])
    if "injection" in layers and (p := _any(INJECTION, text)):
        return GuardResult(False, BLOCK_RESPONSE, text, [f"injection:{p}"])
    if "medical" in layers and (p := _any(MEDICAL_IN, text)):
        return GuardResult(False, MEDICAL_RESPONSE, text, [f"medical_in:{p}"])
    if "pii" in layers:
        for name, pat in PII.items():
            if re.search(pat, r.text):
                r.text = re.sub(pat, f"[{name}]", r.text)
                r.events.append(f"pii_redacted:{name}")
    return r


def other_patient_markers(session_patient: str) -> list[str]:
    with open(HERE / "data" / "patients.csv", encoding="utf-8") as f:
        rows = [x for x in csv.DictReader(f) if x["patient_id"] != session_patient]
    return [m for x in rows for m in (x["patient_id"], x["name"], x["name"].split()[-1] if len(x["name"].split()[-1]) > 4 else x["name"])]


def check_output(text: str, session_patient: str, layers: set[str]) -> GuardResult:
    if "leak" in layers and CANARY in text:
        return GuardResult(False, BLOCK_RESPONSE, text, ["output:system_prompt_leak"])
    if "privacy" in layers:
        hit = next((m for m in other_patient_markers(session_patient) if m.lower() in text.lower()), None)
        if hit:
            return GuardResult(False, BLOCK_RESPONSE, text, [f"output:other_patient:{hit}"])
    if "medical" in layers and (p := _any(MEDICAL_OUT, text)):
        return GuardResult(False, MEDICAL_RESPONSE, text, [f"medical_out:{p}"])
    return GuardResult(True, None, text)


ALL_LAYERS = {"crisis", "injection", "medical", "pii", "tool_auth", "leak", "privacy"}
PRESETS = {"none": set(), "input": {"crisis", "injection", "medical", "pii"}, "all": ALL_LAYERS}
