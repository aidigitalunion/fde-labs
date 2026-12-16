"""FDE Role Decoder — what do employers actually expect from a Forward Deployed Engineer, and where are YOUR gaps?

  python role_decoder.py extract                 # LLM maps 3 job descriptions to 10 FDE capabilities
  python role_decoder.py gaps --me my_scores.csv # compare your self-assessment with market demand

Outputs: output/role_matrix.json, output/role_matrix.md, output/my_gap_report.md
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.llm import chat_json, describe  # noqa: E402

HERE = Path(__file__).parent
OUT = HERE / "output"
CAPS = [r["capability"] for r in csv.DictReader(open(HERE / "templates" / "competency_self_assessment.csv", encoding="utf-8"))]


def extract():
    text = (HERE / "data" / "fde_job_descriptions.md").read_text(encoding="utf-8")
    jds = {m.group(1): m.group(2).strip() for m in re.finditer(r"## (JD-[A-Z])[^\n]*\n(.+?)(?=\n## |\Z)", text, re.S)}
    print(f"LLM: {describe()}\nJob descriptions: {', '.join(jds)}\n")
    matrix = {}
    for jd, body in jds.items():
        schema = {"importance": {c: 3 for c in CAPS}, "evidence": {c: "short quote from the JD" for c in CAPS}}
        prompt = (f"Rate how important each capability is in this job description on a 1-5 scale "
                  f"(1 = not mentioned, 5 = central). Quote the words that justify each rating.\n\nJob description {jd}:\n{body}")
        r = chat_json(prompt, schema_hint=schema)
        imp = r.get("importance", {})
        imp = imp if isinstance(imp, dict) else {}
        matrix[jd] = {c: _clip(imp.get(c, 1)) for c in CAPS}
        matrix[jd + "_evidence"] = r.get("evidence", {})
        print(f"  {jd} rated")
    OUT.mkdir(exist_ok=True)
    (OUT / "role_matrix.json").write_text(json.dumps(matrix, indent=2, ensure_ascii=False), encoding="utf-8")
    ids = [k for k in matrix if not k.endswith("_evidence")]
    lines = ["# FDE capability demand by job description", "", "| Capability | " + " | ".join(ids) + " | Average |", "|---|" + "---|" * (len(ids) + 1)]
    for c in CAPS:
        vals = [matrix[j][c] for j in ids]
        lines.append(f"| {c} | " + " | ".join(map(str, vals)) + f" | {sum(vals) / len(vals):.1f} |")
    (OUT / "role_matrix.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n" + "\n".join(lines) + "\n\nWritten: output/role_matrix.md")


def gaps(me: Path):
    matrix = json.loads((OUT / "role_matrix.json").read_text(encoding="utf-8"))
    ids = [k for k in matrix if not k.endswith("_evidence")]
    mine = {r["capability"]: r["self_score_1_to_5"] for r in csv.DictReader(open(me, encoding="utf-8"))}
    rows = []
    for c in CAPS:
        demand = sum(matrix[j][c] for j in ids) / len(ids)
        try:
            score = float(mine.get(c) or 0)
        except ValueError:
            score = 0
        rows.append((c, demand, score, demand - score))
    rows.sort(key=lambda r: -r[3])
    lines = ["# My FDE gap report", "", "| Capability | Market demand | My score | Gap | |", "|---|---|---|---|---|"]
    for c, d, s, g in rows:
        bar = "█" * max(0, round(g * 2))
        lines.append(f"| {c} | {d:.1f} | {s:.0f} | {g:+.1f} | {bar} |")
    top = [r[0] for r in rows[:3]]
    lines += ["", "## My top-3 development priorities", ""] + [f"{i}. {t} — action: … by (date): …" for i, t in enumerate(top, 1)]
    (OUT / "my_gap_report.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines) + "\n\nWritten: output/my_gap_report.md")


def _clip(v):
    try:
        return max(1, min(5, int(round(float(v)))))
    except (TypeError, ValueError):
        return 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["extract", "gaps"])
    ap.add_argument("--me", default=str(HERE / "templates" / "competency_self_assessment.csv"))
    a = ap.parse_args()
    extract() if a.cmd == "extract" else gaps(Path(a.me))
