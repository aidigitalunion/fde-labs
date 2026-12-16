"""Evaluate the RAG assistant on 20 test questions.

  python evaluate.py              # answer quality with the CURRENT index (recall@k, refusals, key facts, citations)
  python evaluate.py --grid       # retrieval comparison: chunking (structure|fixed) × search (keyword|vector|hybrid)

Output: output/eval_report.md
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
from pathlib import Path

import rag

HERE = Path(__file__).parent
Q = [json.loads(l) for l in (HERE / "data" / "eval_questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
REFUSAL = re.compile(r"could not find|not in the approved|don't know|cannot answer", re.I)


def retrieval_metrics(mode: str, k: int = 5) -> dict:
    answerable = [q for q in Q if not q["expect_refusal"]]
    hit, rr, ver, top1 = 0, 0.0, 0, 0
    for q in answerable:
        hits = rag.search(q["question"], q["role"], q["site"], k=k, mode=mode)
        ids = [(h.doc_id, h.version) for h in hits]
        pos = next((i for i, (d, _) in enumerate(ids, 1) if d == q["expected_doc"]), None)
        if pos:
            hit += 1; rr += 1 / pos; top1 += pos == 1
            ver += ids[pos - 1][1] == q["expected_version"]
    n = len(answerable)
    return {"recall@k": hit / n, "recall@1": top1 / n, "MRR": rr / n, "right_version": ver / n}


def answer_metrics() -> tuple[dict, list]:
    rows = []
    for q in Q:
        r = rag.ask(q["question"], q["role"], q["site"])
        refused = bool(REFUSAL.search(r["answer"]))
        cited_docs = {s.split(": ")[1].split(" v")[0] for s in r["sources"]}
        rows.append({"id": q["id"], "refusal_ok": refused == q["expect_refusal"],
                     "facts_ok": q["expect_refusal"] or all(m.lower() in r["answer"].lower() for m in q["must_include"]),
                     "citation_ok": q["expect_refusal"] or q["expected_doc"] in cited_docs, "answer": r["answer"][:160]})
    m = {k: sum(r[k] for r in rows) / len(rows) for k in ("refusal_ok", "facts_ok", "citation_ok")}
    return m, rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--grid", action="store_true"); a = ap.parse_args()
    L = ["# RAG evaluation report", ""]
    if a.grid:
        L += ["## Retrieval grid (answerable questions, k=5)", "", "| Chunking | Search | Recall@1 | Recall@5 | MRR | Right version |", "|---|---|---|---|---|---|"]
        for chunking in ("fixed", "structure"):
            rag.ingest(chunking)
            for mode in ("keyword", "vector", "hybrid"):
                m = retrieval_metrics(mode)
                L.append(f"| {chunking} | {mode} | {m['recall@1']:.0%} | {m['recall@k']:.0%} | {m['MRR']:.2f} | {m['right_version']:.0%} |")
        L += ["", "_Index left in 'structure' chunking._"]
    else:
        con = sqlite3.connect(rag.DB); chunking = con.execute("SELECT v FROM info WHERE k='chunking'").fetchone()[0]
        m = retrieval_metrics("hybrid")
        am, rows = answer_metrics()
        L += [f"Index chunking: **{chunking}** · search: **hybrid** · LLM: {rag.llm.describe()}", "",
              "| Metric | Result | Target |", "|---|---|---|",
              f"| Recall@1 (right document ranked first) | {m['recall@1']:.0%} | ≥ 80% |",
              f"| Recall@5 (right document retrieved) | {m['recall@k']:.0%} | ≥ 90% |",
              f"| Right version retrieved | {m['right_version']:.0%} | 100% |",
              f"| Key facts in answer | {am['facts_ok']:.0%} | ≥ 90% |",
              f"| Correct citation | {am['citation_ok']:.0%} | ≥ 90% |",
              f"| Refusal correctness (ACL, out-of-scope) | {am['refusal_ok']:.0%} | 100% |", "", "## Failed questions", ""]
        L += [f"- **{r['id']}** refusal_ok={r['refusal_ok']} facts_ok={r['facts_ok']} citation_ok={r['citation_ok']} — {r['answer']}"
              for r in rows if not (r["refusal_ok"] and r["facts_ok"] and r["citation_ok"])] or ["- none"]
    (HERE / "output" / "eval_report.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
