"""Knowledge check (20 questions).
  python assessment/take_quiz.py --name "Your Name"                     # interactive
  python assessment/take_quiz.py --name "Your Name" --answers my.txt    # non-interactive: a file with 20 letters, e.g. 'cbbbbbbbbbbbcabbccc bb'
Writes output/quiz_<name>.json (used by score_assessment.py)."""
import argparse
import json
import random
import re
from collections import defaultdict
from pathlib import Path

import yaml

H = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--name", required=True)
ap.add_argument("--answers")
ap.add_argument("--shuffle", action="store_true")
a = ap.parse_args()
qs = yaml.safe_load((H / "assessment" / "quiz.yaml").read_text(encoding="utf-8"))
given = list(re.sub(r"[^a-d]", "", Path(a.answers).read_text().lower())) if a.answers else None
order = random.sample(qs, len(qs)) if a.shuffle and not given else qs
score, by_mod, wrong = 0, defaultdict(lambda: [0, 0]), []
for i, q in enumerate(order):
    if given:
        ans = given[i] if i < len(given) else ""
    else:
        print(f"\n{q['id']} (Module {q['module']}): {q['q']}")
        for k, v in q["options"].items():
            print(f"   {k}) {v}")
        ans = input("Your answer (a-d): ").strip().lower()[:1]
    ok = ans == q["answer"]
    score += ok
    by_mod[q["module"]][0] += ok
    by_mod[q["module"]][1] += 1
    if not ok:
        wrong.append({"id": q["id"], "module": q["module"], "your": ans, "correct": q["answer"], "q": q["q"]})
pct = score / len(qs)
res = {"name": a.name, "score": score, "total": len(qs), "percent": round(pct, 3), "passed": pct >= 0.7,
       "by_module": {str(k): v for k, v in sorted(by_mod.items())}, "wrong": wrong}
(H / "output").mkdir(exist_ok=True)
slug = re.sub(r"\W+", "_", a.name)
out = H / "output" / f"quiz_{slug}.json"
out.write_text(json.dumps(res, indent=2), encoding="utf-8")
print(f"\nScore {score}/{len(qs)} = {pct:.0%} → {'PASS' if res['passed'] else 'not yet (70 % needed)'}")
for w in wrong:
    print(f"  ✗ {w['id']} (Module {w['module']}): correct answer {w['correct']} — revisit that lab")
print(f"Written {out.relative_to(H)}")
