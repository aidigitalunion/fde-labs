"""Executive Q&A drill: answer hard questions under time pressure; get scored and a follow-up question.

  python qa/qa_drill.py                       # 3 random questions, 90 s each, interactive
  python qa/qa_drill.py --persona CISO --n 2
  python qa/qa_drill.py --answers my_answers.yaml   # non-interactive: [{question_index: 0, answer: "..."}]

Scoring = coverage of the key points (must_cover) + an LLM 'executive' rating of clarity and directness (1-5) + a follow-up question.
"""
import argparse
import json
import random
import re
import sys
import time
from pathlib import Path

import yaml

H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H.parent))
from common import llm  # noqa: E402

QS = yaml.safe_load((H / "qa" / "exec_questions.yaml").read_text(encoding="utf-8"))


def score(q, answer, seconds):
    al = answer.lower()
    covered = [k for k in q["must_cover"] if k.split()[0][:5] in al]
    j = llm.chat_json(f"You are the {q['persona']} of a mid-size company. Question: {q['question']}\nAnswer given: {answer}\n"
                      "Rate clarity and directness 1-5 (5 = clear answer in the first sentence, concrete, no jargon) and ask ONE sharp follow-up question.",
                      system="You are a demanding executive.", schema_hint='{"clarity": 3, "follow_up": "..."}')
    return {"persona": q["persona"], "question": q["question"], "answer": answer, "seconds": round(seconds), "covered": covered,
            "missing": [k for k in q["must_cover"] if k not in covered], "coverage": len(covered) / len(q["must_cover"]),
            "clarity": int(j.get("clarity", 0) or 0), "follow_up": j.get("follow_up", "")}


def _mock(messages, tools, json_mode):
    if not messages or "demanding executive" not in messages[0]["content"]:
        return None
    ans = messages[-1]["content"].split("Answer given:", 1)[1].split("\nRate", 1)[0].strip()
    first = re.split(r"(?<=[.!?])\s", ans)[0]
    clarity = 2 if len(ans.split()) < 12 else 4 if len(first.split()) <= 25 else 3
    return llm.LLMResponse(json.dumps({"clarity": clarity, "follow_up": "And how will you prove that within the pilot?"}), [], {"input_tokens": 200, "output_tokens": 30}, "mock")


if llm.PROVIDER == "mock":
    llm.MOCK_HANDLERS.append(_mock)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--persona")
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--seconds", type=int, default=90)
    ap.add_argument("--answers")
    a = ap.parse_args()
    pool = [q for q in QS if not a.persona or q["persona"].lower() == a.persona.lower()]
    res = []
    if a.answers:
        for item in yaml.safe_load(Path(a.answers).read_text(encoding="utf-8")):
            res.append(score(QS[item["question_index"]], item["answer"], 0))
    else:
        for q in random.sample(pool, min(a.n, len(pool))):
            print(f"\n🎤 {q['persona']}: {q['question']}\n   (you have {a.seconds} s — type your answer, Enter to finish)")
            t0 = time.time()
            ans = input("> ")
            res.append(score(q, ans, time.time() - t0))
    for r in res:
        late = " ⏱️ too long" if r["seconds"] > a.seconds else ""
        print(f"\n{r['persona']}: coverage {r['coverage']:.0%} (missing: {', '.join(r['missing']) or '—'}) · clarity {r['clarity']}/5{late}")
        print(f"   ↪ follow-up: {r['follow_up']}")
    (H / "output").mkdir(exist_ok=True)
    (H / "output" / "qa_drill_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("\nWritten output/qa_drill_results.json")
