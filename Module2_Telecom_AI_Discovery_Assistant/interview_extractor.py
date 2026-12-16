"""Interview extractor — turns interview transcripts into structured, quantified pain points.

  python interview_extractor.py

Output: output/pain_points.json and output/pain_points.csv (open in Excel; this is your evidence table)
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.llm import chat_json, describe  # noqa: E402

HERE = Path(__file__).parent
OUT = HERE / "output"
FIELDS = ["pain", "who_feels_it", "frequency_or_volume", "impact", "quote", "root_cause_hypothesis", "ai_could_help"]
SCHEMA = {"pain_points": [{
    "pain": "short description of the problem",
    "who_feels_it": "role",
    "frequency_or_volume": "number from the text, or 'unknown'",
    "impact": "time, money, satisfaction or risk impact, quantified if stated",
    "quote": "exact words from the interview",
    "root_cause_hypothesis": "why it happens (mark 'hypothesis')",
    "ai_could_help": "yes / partly / no — and how, in one sentence"}]}

PROMPT = """You are an FDE analysing a discovery interview at a telecom operator.
Extract every distinct pain point. Use ONLY facts in the transcript; copy numbers exactly; the quote must be verbatim.
If something is not stated, write 'unknown'. Do not merge different pains.

Interview: {name}
\"\"\"{text}\"\"\""""


def normalise(item, source: str) -> dict:
    if not isinstance(item, dict):
        item = {"pain": str(item)}
    row = {f: str(item.get(f, "unknown")).strip() for f in FIELDS}
    row["source"] = source
    return row


def main():
    print(f"LLM: {describe()}\n")
    rows = []
    for f in sorted((HERE / "data" / "interviews").glob("*.md")):
        res = chat_json(PROMPT.format(name=f.stem, text=f.read_text(encoding="utf-8")), schema_hint=SCHEMA)
        items = res.get("pain_points", []) if isinstance(res, dict) else []
        items = items if isinstance(items, list) else [items]
        rows += [normalise(i, f.stem) for i in items]
        print(f"  {f.stem}: {len(items)} pain points")
    OUT.mkdir(exist_ok=True)
    (OUT / "pain_points.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    with open(OUT / "pain_points.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS + ["source"]); w.writeheader(); w.writerows(rows)
    print(f"\n{len(rows)} pain points written to output/pain_points.csv")


if __name__ == "__main__":
    main()
