"""Manual knowledge: deterministic lookups first (error-code tables, safety sections), keyword search second."""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

MANUALS = Path(__file__).resolve().parents[1] / "data" / "manuals"


@lru_cache
def load() -> dict[str, dict]:
    out = {}
    for f in MANUALS.glob("*.md"):
        text = f.read_text(encoding="utf-8")
        eq = re.search(r"^equipment:\s*(\S+)", text, re.M).group(1).upper()
        sections = dict(re.findall(r"^## (.+?)\n(.*?)(?=^## |\Z)", text, re.M | re.S))
        codes = {}
        for row in re.findall(r"^\| ([A-Z]\d{2,3}) \| (.+?) \| (.+?) \| (.+?) \|$", sections.get("Error codes", sections.get("Error codes / alarms", "")), re.M):
            codes[row[0]] = {"meaning": row[1], "causes": row[2], "checks": row[3]}
        safety = [l.lstrip("- ").strip() for l in sections.get("Safety", "").splitlines() if l.strip().startswith("-")]
        out[eq] = {"file": f.name, "title": text.splitlines()[0].lstrip("# "), "sections": sections, "codes": codes, "safety": safety}
    return out


def equipment_list() -> list[str]:
    return sorted(load())


def lookup(equipment: str, code: str | None) -> dict | None:
    m = load().get(equipment)
    return m["codes"].get(code) if m and code else None


def safety(equipment: str) -> list[str]:
    m = load().get(equipment)
    return m["safety"] if m else ["Unknown equipment: follow the generic lock-out/tag-out procedure and contact the service desk."]


def context(equipment: str, code: str | None, symptoms: str) -> tuple[str, list[str]]:
    """Text given to the LLM + source references."""
    m = load().get(equipment)
    if not m:
        return "", []
    parts, refs = [], []
    hit = lookup(equipment, code)
    if hit:
        parts.append(f"[{m['file']} › Error codes › {code}] Meaning: {hit['meaning']}. Likely causes: {hit['causes']}. Checks: {hit['checks']}.")
        refs.append(f"{m['file']} › Error codes › {code}")
    words = set(re.findall(r"[a-z]{4,}", symptoms.lower()))
    for name, body in m["sections"].items():
        if name.lower().startswith("error codes") and hit:
            continue
        if words & set(re.findall(r"[a-z]{4,}", body.lower())) or name in ("Parts", "Escalation"):
            parts.append(f"[{m['file']} › {name}]\n{body.strip()}")
            refs.append(f"{m['file']} › {name}")
    return "\n\n".join(parts), refs


def escalation_rule(equipment: str, code: str | None) -> str | None:
    """Return the manual's escalation sentence if it mentions this error code."""
    m = load().get(equipment)
    if not m or not code:
        return None
    for sentence in re.split(r"(?<=[.!?])\s+", m["sections"].get("Escalation", "")):
        if re.search(rf"\b{re.escape(code)}\b", sentence):
            return sentence.strip()
    return None
