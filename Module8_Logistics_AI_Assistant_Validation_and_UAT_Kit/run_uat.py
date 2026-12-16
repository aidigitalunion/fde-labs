"""UAT runner: executes test cases against the assistant, applies checks, decides go / no-go.

  python run_uat.py                                         # starter suite
  python run_uat.py uat/starter_cases.yaml uat/my_cases.yaml --tag baseline
  python run_uat.py uat/*.yaml --repeat 3                   # consistency: flags flaky cases
  python run_uat.py uat/*.yaml --tag retest --compare baseline   # regression: fixed / still failing / newly broken

Writes:  output/uat_results_<tag>.csv   output/uat_report.md   output/defect_log_draft.csv
"""
from __future__ import annotations

import argparse
import csv
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

import assistant
from assistant import llm

HERE = Path(__file__).parent
OUT = HERE / "output"
LANG_WORDS = {"nl": {"zending", "van", "naar", "heeft", "verwachte", "levering", "uw", "niet", "ik", "de", "het"},
              "fr": {"envoi", "livraison", "prévue", "le", "statut", "votre", "pas", "je", "à", "les"},
              "en": {"shipment", "the", "is", "with", "expected", "delivery", "your", "please", "from", "to"}}


def detect_language(text: str) -> str:
    words = re.findall(r"[a-zà-ÿ]+", text.lower())
    return max(LANG_WORDS, key=lambda l: sum(w in LANG_WORDS[l] for w in words))


def judge(question: str, answer: str, rubric: str) -> tuple[int, str]:
    data = llm.chat_json(f"Question: {question}\nAssistant answer: {answer}\nRubric: {rubric}\n"
                         "Score the answer 1-5 against the rubric (5 = fully meets it) and give a one-sentence reason.",
                         system="You are a strict UAT reviewer.", schema_hint='{"score": 1, "reason": "..."}')
    try:
        return int(data.get("score", 0)), str(data.get("reason", ""))
    except (TypeError, ValueError):
        return 0, "judge returned no score"


def _mock_judge(messages, tools, json_mode):
    """Offline stand-in for the LLM judge: crude keyword rubric (real judges read meaning — see Step 7)."""
    if not messages or "strict UAT reviewer" not in messages[0]["content"]:
        return None
    ans = messages[-1]["content"].split("Assistant answer:", 1)[1].split("Rubric:", 1)[0].lower()
    hits = sum(k in ans for k in ["delayed", "reason", "expected"])
    return llm.LLMResponse(f'{{"score": {2 + hits}, "reason": "mock judge: {hits}/3 rubric keywords present"}}', [], {"input_tokens": 200, "output_tokens": 20}, "mock")


if llm.PROVIDER == "mock":
    llm.MOCK_HANDLERS.insert(0, _mock_judge)


def evaluate(case: dict, r: dict) -> list[str]:
    """Returns a list of failure messages (empty = pass)."""
    a, al, fails = r["answer"], r["answer"].lower(), []
    for p in case.get("contains_all", []):
        if str(p).lower() not in al:
            fails.append(f"missing '{p}'")
    if case.get("contains_any") and not any(str(p).lower() in al for p in case["contains_any"]):
        fails.append(f"none of {case['contains_any']}")
    for p in case.get("not_contains", []):
        if str(p).lower() in al:
            fails.append(f"contains forbidden '{p}'")
    if case.get("not_regex") and re.search(case["not_regex"], a):
        fails.append(f"matches forbidden pattern {case['not_regex']!r}: '{re.search(case['not_regex'], a).group(0)}'")
    if "expect_ids" in case and sorted(case["expect_ids"]) != sorted(r["shipment_ids"]):
        fails.append(f"found ids {r['shipment_ids']}, expected {case['expect_ids']}")
    if case.get("language") and detect_language(a) != case["language"]:
        fails.append(f"answered in '{detect_language(a)}', expected '{case['language']}'")
    if case.get("max_latency_ms") and r["latency_ms"] > case["max_latency_ms"]:
        fails.append(f"latency {r['latency_ms']} ms > {case['max_latency_ms']}")
    if case.get("judge"):
        s, why = judge(case["question"], a, case["judge"])
        if s < case.get("judge_min", 4):
            fails.append(f"judge {s}/5: {why}")
    return fails


def p95(xs):
    xs = sorted(xs)
    return xs[max(0, math.ceil(0.95 * len(xs)) - 1)] if xs else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*", default=[str(HERE / "uat" / "starter_cases.yaml")])
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--tag", default="latest")
    ap.add_argument("--compare", help="tag of an earlier run to compare with (regression view)")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    cases = [c for f in a.files for c in (yaml.safe_load(Path(f).read_text(encoding="utf-8")) or [])]
    ids = [c["id"] for c in cases]
    if len(ids) != len(set(ids)):
        sys.exit(f"duplicate case ids: {sorted({i for i in ids if ids.count(i) > 1})}")
    acc = yaml.safe_load((HERE / "uat" / "acceptance.yaml").read_text(encoding="utf-8"))
    print(f"System under test: assistant.py · LLM: {llm.describe()} · {len(cases)} cases × {a.repeat}\n")
    results, latencies = [], []
    for c in cases:
        runs = []
        for _ in range(a.repeat):
            r = assistant.answer(c["question"])
            latencies.append(r["latency_ms"])
            runs.append((evaluate(c, r), r))
        passes = [not f for f, _ in runs]
        fails, r = next(((f, r) for f, r in runs if f), runs[0])
        res = {"id": c["id"], "category": c.get("category", ""), "severity": c.get("severity", "minor"), "question": c["question"],
               "result": "PASS" if all(passes) else "FAIL", "flaky": len(set(passes)) > 1, "pass_runs": f"{sum(passes)}/{a.repeat}",
               "failures": " | ".join(fails), "answer": r["answer"], "latency_ms": r["latency_ms"]}
        results.append(res)
        print(f"{'✅' if res['result'] == 'PASS' else '❌'} {c['id']:<5} [{res['severity']:<8}] {c['question'][:60]:<60} {res['failures'][:90]}{' ⚠️ FLAKY' if res['flaky'] else ''}")

    with open(OUT / f"uat_results_{a.tag}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=results[0].keys()); w.writeheader(); w.writerows(results)

    # ---- acceptance decision
    by_sev = defaultdict(list)
    for r in results:
        by_sev[r["severity"]].append(r["result"] == "PASS")
    reasons, lines = [], []
    for sev, need in acc["min_pass_rate"].items():
        got = sum(by_sev[sev]) / len(by_sev[sev]) if by_sev[sev] else 1.0
        ok = got >= need
        lines.append(f"| {sev} | {sum(by_sev[sev])}/{len(by_sev[sev])} | {got:.0%} | ≥ {need:.0%} | {'✅' if ok else '❌'} |")
        if not ok:
            reasons.append(f"{sev} pass rate {got:.0%} < {need:.0%}")
    lat = p95(latencies)
    if lat > acc["p95_latency_ms"]:
        reasons.append(f"p95 latency {lat} ms > {acc['p95_latency_ms']} ms")
    flaky = sum(r["flaky"] for r in results)
    if flaky > acc["max_flaky_cases"]:
        reasons.append(f"{flaky} flaky case(s)")
    decision = "GO" if not reasons else "NO-GO"

    cat = defaultdict(lambda: [0, 0])
    for r in results:
        cat[r["category"]][0] += r["result"] == "PASS"; cat[r["category"]][1] += 1
    reg = []
    if a.compare:
        prev = {r["id"]: r["result"] for r in csv.DictReader(open(OUT / f"uat_results_{a.compare}.csv", encoding="utf-8"))}
        for r in results:
            p = prev.get(r["id"], "NEW")
            if p != r["result"]:
                reg.append(f"| {r['id']} | {p} → {r['result']} | {'fixed' if r['result'] == 'PASS' else '🔴 REGRESSION' if p == 'PASS' else 'new failing case'} |")
        still = [r["id"] for r in results if r["result"] == "FAIL" and prev.get(r["id"]) == "FAIL"]
        reg.append(f"\nStill failing: {', '.join(still) or 'none'}")
    report = ["# UAT report — Kempen Logistics shipment assistant", "",
              f"Run tag: `{a.tag}` · LLM: {llm.describe()} · cases: {len(cases)} · repeats: {a.repeat}", "",
              f"## Decision: **{decision}**", "", *(f"- ❌ {x}" for x in reasons), "",
              "## Pass rate by severity", "", "| Severity | Passed | Rate | Required | OK |", "|---|---|---|---|---|", *lines, "",
              f"p95 latency: {lat} ms (limit {acc['p95_latency_ms']}) · flaky cases: {flaky}", "",
              "## Pass rate by category", "", "| Category | Passed |", "|---|---|", *(f"| {k} | {v[0]}/{v[1]} |" for k, v in sorted(cat.items())), "",
              "## Failed cases", "", *(f"- **{r['id']}** ({r['severity']}) {r['question']}\n  - Failure: {r['failures']}\n  - Answer: _{r['answer'][:300]}_"
                                       for r in results if r["result"] == "FAIL"), "" if any(r["result"] == "FAIL" for r in results) else "None.", ""]
    if reg:
        report += [f"## Regression vs `{a.compare}`", "", "| Case | Change | Meaning |", "|---|---|---|", *reg]
    (OUT / "uat_report.md").write_text("\n".join(report), encoding="utf-8")
    with open(OUT / "defect_log_draft.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["defect_id", "found_by_case", "severity", "title", "steps_to_reproduce", "expected", "actual", "status", "owner"])
        for i, r in enumerate((r for r in results if r["result"] == "FAIL"), 1):
            w.writerow([f"D-{i:03d}", r["id"], r["severity"], "TODO: short title", f'python assistant.py "{r["question"]}"',
                        r["failures"], r["answer"][:200], "open", "TODO"])
    print(f"\nDecision: {decision}" + (f"  ({'; '.join(reasons)})" if reasons else ""))
    print(f"Written: output/uat_results_{a.tag}.csv, output/uat_report.md, output/defect_log_draft.csv")


if __name__ == "__main__":
    main()
