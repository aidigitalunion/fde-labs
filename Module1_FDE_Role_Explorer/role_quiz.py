"""Step 2: Where does the FDE role come from, and why does it matter now?

  python role_quiz.py                      # interactive: answer A, B, C or D
  python role_quiz.py --answers BBCBABCBBC # non-interactive (used by check_lab.py)

Every answer is explained, right or wrong. Result: output/quiz_result.md
"""
import argparse
import json

from labkit import HERE, write

Q = json.loads((HERE / "data" / "role_quiz.json").read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--answers", help="for example BBCBABCBBC")
    a = ap.parse_args()
    given = list(a.answers.upper()) if a.answers else []
    score, lines = 0, ["# FDE role quiz", ""]
    for i, q in enumerate(Q, 1):
        print(f"\nQuestion {i}/{len(Q)}: {q['q']}")
        for o in q["options"]:
            print("   " + o)
        if given:
            ans = given[i - 1] if i - 1 < len(given) else "?"
            print(f"Your answer: {ans}")
        else:
            ans = ""
            while ans not in ("A", "B", "C", "D"):
                ans = input("Your answer (A/B/C/D): ").strip().upper()[:1]
        ok = ans == q["answer"]
        score += ok
        print(("  Correct. " if ok else f"  Not quite. The answer is {q['answer']}. ") + q["why"])
        lines += [f"**{i}. {q['q']}**", f"- Your answer: {ans} {'(correct)' if ok else '(answer: ' + q['answer'] + ')'}", f"- Why: {q['why']}", ""]
    verdict = ("You can explain the role clearly." if score >= 8 else
               "Good start. Re-read the explanations you missed." if score >= 5 else
               "Review the module slides on the FDE role, then try again.")
    print(f"\nScore: {score}/{len(Q)}. {verdict}")
    write("quiz_result.md", "\n".join([f"Score: **{score}/{len(Q)}**. {verdict}", ""] + lines))


if __name__ == "__main__":
    main()
