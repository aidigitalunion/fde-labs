"""RFP Analyser — turns a customer RFP (PDF or Markdown) into a structured needs analysis.

  python rfp_analyser.py                                   # analyse the sample RFP (PDF)
  python rfp_analyser.py --file data/my_rfp.pdf            # your own document
  python rfp_analyser.py --prompt prompts/my_prompt.txt    # try your improved prompt

Outputs: output/rfp_analysis.json  and  output/rfp_brief.md
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import chat_json, describe  # noqa: E402

HERE = Path(__file__).parent
OUT = HERE / "output"

SCHEMA = {
    "explicit_requirements": ["requirement stated in the text"],
    "stakeholders": ["role — what they care about"],
    "constraints": ["budget, time, technical, legal constraint"],
    "risks": ["risk for the customer or the supplier"],
    "hidden_needs": ["need the customer did not write down but clearly has"],
    "questions_for_customer": ["clarification question to ask"],
    "ai_suitability": "where AI fits and where it must not be used, one paragraph",
}

PROMPT = """You are a senior Forward Deployed Engineer reading a customer's RFP section.
Extract facts ONLY from the text. Quote numbers exactly. Do not invent requirements.
For hidden_needs, reason about what the customer will need to succeed (e.g. change management, data quality),
and mark each with 'inferred:'.

RFP section:
\"\"\"{section}\"\"\""""


def read_document(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        return "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
    return path.read_text(encoding="utf-8")


def split_sections(text: str, max_chars: int = 2500) -> list[str]:
    """Split on numbered headings like '3. Scope ...' so each LLM call sees one coherent section."""
    parts = re.split(r"\n(?=#{0,3}\s*\d{1,2}\.\s+[A-Z])", "\n" + text)
    sections, buf = [], ""
    for p in (p.strip() for p in parts if p.strip()):
        if len(buf) + len(p) < max_chars:
            buf = f"{buf}\n\n{p}" if buf else p
        else:
            if buf:
                sections.append(buf)
            buf = p
    if buf:
        sections.append(buf)
    return sections


def merge(results: list[dict]) -> dict:
    merged: dict = {k: [] for k in SCHEMA if isinstance(SCHEMA[k], list)}
    merged["ai_suitability"] = []
    for r in results:
        for k in merged:
            v = r.get(k)
            items = v if isinstance(v, list) else ([v] if v else [])
            for it in items:
                it = str(it).strip()
                if it and it.lower() not in {x.lower() for x in merged[k]}:
                    merged[k].append(it)
    return merged


def write_brief(analysis: dict, source: str, meta: dict) -> str:
    lines = [f"# Customer needs analysis — {source}", "",
             f"_Generated {time.strftime('%Y-%m-%d %H:%M')} with {meta['llm']} · {meta['sections']} sections · {meta['seconds']} s_", "",
             "> Review every line against the source document before sharing. The model can miss or invent details.", ""]
    titles = {"explicit_requirements": "Explicit requirements", "stakeholders": "Stakeholders", "constraints": "Constraints",
              "risks": "Risks", "hidden_needs": "Hidden needs (inferred)", "questions_for_customer": "Questions for the customer",
              "ai_suitability": "Where AI fits — and where it must not"}
    for k, t in titles.items():
        lines += [f"## {t}", ""] + [f"- {x}" for x in analysis.get(k, [])] + [""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default=str(HERE / "data" / "rfp_meerhoven_citizen_services.pdf"))
    ap.add_argument("--prompt", help="text file with your own prompt; must contain {section}")
    a = ap.parse_args()
    prompt = Path(a.prompt).read_text(encoding="utf-8") if a.prompt else PROMPT
    text = read_document(Path(a.file))
    sections = split_sections(text)
    print(f"LLM: {describe()}\nDocument: {Path(a.file).name} — {len(text):,} characters, {len(sections)} sections\n")
    t0, results = time.time(), []
    for i, s in enumerate(sections, 1):
        print(f"  analysing section {i}/{len(sections)} ...", flush=True)
        results.append(chat_json(prompt.format(section=s), schema_hint=SCHEMA))
    analysis = merge(results)
    meta = {"llm": describe(), "sections": len(sections), "seconds": round(time.time() - t0, 1)}
    OUT.mkdir(exist_ok=True)
    (OUT / "rfp_analysis.json").write_text(json.dumps({"meta": meta, **analysis}, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT / "rfp_brief.md").write_text(write_brief(analysis, Path(a.file).name, meta), encoding="utf-8")
    print("\nCounts:", {k: len(v) for k, v in analysis.items()})
    print("Written: output/rfp_analysis.json and output/rfp_brief.md")


if __name__ == "__main__":
    main()
