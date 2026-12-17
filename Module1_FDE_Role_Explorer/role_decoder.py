"""Steps 4 and 5: what do employers expect from an FDE, and where are YOUR gaps?

  python role_decoder.py extract   # Step 4: the LLM maps 5 job descriptions to 10 FDE capabilities
  python role_decoder.py gaps      # Step 5: compares my_work/my_scores.csv with market demand
  python role_decoder.py gaps --me data/example_scores.csv

Outputs: output/role_matrix.md, output/competency_matrix.md (deliverable 1)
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
from labkit import my_copy  # noqa: E402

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
    print("\nThe ratings are a model's reading of the text. Check two of them against the job description: do you agree?")
    OUT.mkdir(exist_ok=True)
    (OUT / "role_matrix.json").write_text(json.dumps(matrix, indent=2, ensure_ascii=False), encoding="utf-8")
    ids = [k for k in matrix if not k.endswith("_evidence")]
    lines = ["# FDE capability demand by job description", "", "| Capability | " + " | ".join(ids) + " | Average |", "|---|" + "---|" * (len(ids) + 1)]
    for c in CAPS:
        vals = [matrix[j][c] for j in ids]
        lines.append(f"| {c} | " + " | ".join(map(str, vals)) + f" | {sum(vals) / len(vals):.1f} |")
    (OUT / "role_matrix.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n" + "\n".join(lines) + "\n\nWritten: output/role_matrix.md")


def gaps(me: Path | None):
    if not (OUT / "role_matrix.json").exists():
        print("Run Step 4 first:  python role_decoder.py extract")
        return
    if me is None:
        me = my_copy("competency_self_assessment.csv", "my_scores.csv")
        if me is None:
            print("Score each capability 1-5 and add one piece of evidence (a project, a situation, a certificate).")
            return
    matrix = json.loads((OUT / "role_matrix.json").read_text(encoding="utf-8"))
    ids = [k for k in matrix if not k.endswith("_evidence")]
    rows_in = {r["capability"]: r for r in csv.DictReader(open(me, encoding="utf-8-sig"))}
    if not any((r.get("self_score_1_to_5") or "").strip() for r in rows_in.values()):
        print(f"{me.name} has no scores yet. Fill in self_score_1_to_5 and evidence_or_example, then run again.")
        return
    rows = []
    for c in CAPS:
        demand = sum(matrix[j][c] for j in ids) / len(ids)
        r = rows_in.get(c, {})
        try:
            score = float(r.get("self_score_1_to_5") or 0)
        except ValueError:
            score = 0
        rows.append((c, demand, score, demand - score, (r.get("evidence_or_example") or "").strip()))
    rows.sort(key=lambda r: -r[3])
    no_ev = [c for c, _, s, _, e in rows if s >= 3 and not e]
    lines = ["# My FDE competency matrix", "", "Market demand = average importance across the 5 job descriptions (1-5).", "",
             "| Capability | Market demand | My score | Gap | My evidence |", "|---|---|---|---|---|"]
    for c, d, s, g, e in rows:
        bar = "█" * max(0, round(g * 2))
        lines.append(f"| {c} | {d:.1f} | {s:.0f} | {g:+.1f} {bar} | {e or '⚠ no evidence'} |")
    strengths = [r[0] for r in sorted(rows, key=lambda r: r[3])[:2]]
    top = [r[0] for r in rows[:3]]
    lines += ["", f"**Strengths to use on day one:** {', '.join(strengths)}", "",
              "## My top-3 development priorities (next 90 days)", ""] + [f"{i}. **{t}**: action … · evidence I will create … · by (date) …" for i, t in enumerate(top, 1)]
    if no_ev:
        lines += ["", "⚠ You scored these 3 or higher without evidence. Add evidence or lower the score: " + ", ".join(no_ev)]
    text = "\n".join(lines)
    (OUT / "competency_matrix.md").write_text(text, encoding="utf-8")
    print(text + "\n\nWritten: output/competency_matrix.md (deliverable 1). Complete the actions and dates for your top 3.")


def _clip(v):
    try:
        return max(1, min(5, int(round(float(v)))))
    except (TypeError, ValueError):
        return 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["extract", "gaps"])
    ap.add_argument("--me", help="default: my_work/my_scores.csv")
    a = ap.parse_args()
    extract() if a.cmd == "extract" else gaps(Path(a.me) if a.me else None)
