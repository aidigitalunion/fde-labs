"""Step 7: Review your FDE mission brief against the rubric.

  python review_brief.py                    # first run creates my_work/mission_brief.md from the template
  python review_brief.py --coach            # also asks the LLM coach for three improvement points
  python review_brief.py --file data/example_mission_brief.md

Result: output/brief_review.md
"""
import argparse
import re
import sys
from pathlib import Path

from labkit import HERE, my_copy, write

sys.path.insert(0, str(HERE.parent))

CHECKS = [
    ("Problem stated with a cost or pain", lambda s: len(section(s, "1.")) > 40),
    ("Outcome is measurable (has a number)", lambda s: bool(re.search(r"\d", section(s, "2.")))),
    ("Outcome has a deadline", lambda s: bool(re.search(r"week|month|by |date|\d{4}", section(s, "2."), re.I))),
    ("Says what you own", lambda s: filled(s, "I own:")),
    ("Says what you do NOT own, and who does", lambda s: filled(s, "I do not own")),
    ("Names the DPO or data protection", lambda s: bool(re.search(r"\bDPO\b|data protection", s, re.I))),
    ("Names the works council", lambda s: "works council" in s.lower()),
    ("Keeps humans deciding on permits and taxes", lambda s: bool(re.search(r"civil servant|human", s, re.I))),
    ("Handles the chatbot promise from sales", lambda s: bool(re.search(r"chatbot|sales", section(s, "5.") + section(s, "4."), re.I))),
    ("First 30 days filled in", lambda s: all(filled(s, w) for w in ("Week 1:", "Week 2:", "Weeks 3-4:"))),
    ("Links your gaps to support you need", lambda s: len(section(s, "7.")) > 30),
]


def section(s: str, num: str) -> str:
    m = re.search(r"## " + re.escape(num) + r"[^\n]*\n(.*?)(?=\n## |\Z)", s, re.S)
    body = m.group(1) if m else ""
    return re.sub(r"\([^)]*\)", "", body).strip()


def filled(s: str, label: str) -> bool:
    m = re.search(re.escape(label.rstrip(":")) + r"[^\n:]*:\**[ \t]*([^\n]*)", s)
    return bool(m and len(re.sub(r"[*_\s]", "", m.group(1))) > 8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file")
    ap.add_argument("--coach", action="store_true")
    a = ap.parse_args()
    path = Path(a.file) if a.file else my_copy("mission_brief.md", "mission_brief.md")
    if path is None:
        print("Use data/customer_situation.md as your input.")
        return
    s = path.read_text(encoding="utf-8")
    res = [(name, fn(s)) for name, fn in CHECKS]
    ok = sum(r for _, r in res)
    print(f"\nRubric: {ok}/{len(res)}")
    lines = ["# Mission brief review", "", f"Rubric score: **{ok}/{len(res)}**", "", "| Check | Result |", "|---|---|"]
    for name, r in res:
        print(f"  {'✔' if r else '✖'} {name}")
        lines.append(f"| {name} | {'✔' if r else '✖ improve this'} |")
    if a.coach:
        from common.llm import chat
        situation = (HERE / "data" / "customer_situation.md").read_text(encoding="utf-8")
        prompt = ("You are an experienced Forward Deployed Engineer coaching a new FDE. Read the customer situation and the "
                  "mission brief. Give exactly three short, concrete improvement points. Focus on ownership, a measurable outcome, "
                  "stakeholders and risks raised early. Do not rewrite the brief.\n\nCUSTOMER SITUATION:\n" + situation + "\n\nMISSION BRIEF:\n" + s)
        tip = chat([{"role": "user", "content": prompt}], max_tokens=400).text.strip()
        print("\nCoach feedback:\n" + tip)
        lines += ["", "## Coach feedback (LLM)", "", tip, "", "_The coach is a model: check its advice like any other draft._"]
    lines += ["", "## Peer review", "", "Swap briefs with your partner. They answer: *Would I, as the sponsor, sign this? What would I ask first?*"]
    write("brief_review.md", "\n".join(lines))


if __name__ == "__main__":
    main()
