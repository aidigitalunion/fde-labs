"""Final competency assessment: combines self, peer and assessor scores (+ knowledge quiz), shows growth since Module 1,
draws a radar chart and drafts a development plan.

  python assessment/score_assessment.py --name "Example Student" --self data/example_self.csv --peers data/example_peers.csv \
         --assessor data/example_assessor.csv --baseline data/example_module1_baseline.csv --quiz "output/quiz_Example_Student.json"

Your own files: assessment/self_assessment.csv, assessment/peer_reviews.csv, assessment/assessor_scores.csv,
and Module 1's ../Module1_FDE_Role_Decoder_RFP_Analyser/templates/competency_self_assessment.csv (scale 1-5, converted to 1-4).
"""
import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

import yaml

H = Path(__file__).resolve().parents[1]


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def level(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if 1 <= x <= 4 else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--self", dest="self_", default=str(H / "assessment" / "self_assessment.csv"))
    ap.add_argument("--peers", default=str(H / "assessment" / "peer_reviews.csv"))
    ap.add_argument("--assessor", default=str(H / "assessment" / "assessor_scores.csv"))
    ap.add_argument("--baseline", default=str(H.parent / "Module1_FDE_Role_Decoder_RFP_Analyser" / "templates" / "competency_self_assessment.csv"))
    ap.add_argument("--quiz")
    a = ap.parse_args()
    fw = yaml.safe_load((H / "assessment" / "competency_framework.yaml").read_text(encoding="utf-8"))
    caps = [c["name"] for c in fw["capabilities"]]
    W, target = fw["weights"], fw["target_level"]
    s = {r["capability"]: level(r["level_1to4"]) for r in read(a.self_)}
    pe = defaultdict(list)
    for r in read(a.peers):
        if level(r["level_1to4"]):
            pe[r["capability"]].append(level(r["level_1to4"]))
    asr = {r["capability"]: level(r["level_1to4"]) for r in read(a.assessor)}
    base = {}
    if Path(a.baseline).exists():
        for r in read(a.baseline):
            try:
                base[r["capability"]] = 1 + (float(r["self_score_1_to_5"]) - 1) * 3 / 4
            except (TypeError, ValueError, KeyError):
                pass
    rows, missing = [], []
    for c in caps:
        parts = {"self": s.get(c), "peer": sum(pe[c]) / len(pe[c]) if pe[c] else None, "assessor": asr.get(c)}
        if parts["assessor"] is None:
            missing.append(c)
        avail = {k: v for k, v in parts.items() if v is not None}
        final = sum(v * W[k] for k, v in avail.items()) / sum(W[k] for k in avail) if avail else 0
        blind = (parts["self"] - parts["assessor"]) if parts["self"] and parts["assessor"] else 0
        rows.append({"capability": c, **parts, "final": final, "baseline": base.get(c), "blind_spot": blind})
    quiz = json.loads(Path(a.quiz).read_text(encoding="utf-8")) if a.quiz and Path(a.quiz).exists() else None
    avg = sum(r["final"] for r in rows) / len(rows)
    low = [r for r in rows if r["final"] < target - 0.5]
    ready = not missing and avg >= target and not low and (quiz is None or quiz["passed"])
    f = lambda v: "–" if v is None else f"{v:.1f}"
    md = [f"# FDE competency assessment — {a.name}", "", f"Weights: self {W['self']:.0%} · peers {W['peer']:.0%} · assessor {W['assessor']:.0%} · target level {target}", "",
          "| Capability | Module 1 | Self | Peers | Assessor | **Final** | Growth | Note |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        g = r["final"] - r["baseline"] if r["baseline"] else None
        note = "⚠️ over-rates self" if r["blind_spot"] >= 1 else "🔎 under-rates self" if r["blind_spot"] <= -1 else ""
        md.append(f"| {r['capability']} | {f(r['baseline'])} | {f(r['self'])} | {f(r['peer'])} | {f(r['assessor'])} | **{r['final']:.1f}** | "
                  f"{'' if g is None else f'{g:+.1f}'} | {note} |")
    md += ["", f"**Average {avg:.2f}**" + (f" · Quiz {quiz['score']}/{quiz['total']} ({'pass' if quiz['passed'] else 'not passed'})" if quiz else ""), "",
           f"## Readiness: {'✅ READY to deploy as an FDE (level ' + str(target) + ')' if ready else '🟠 NOT YET — see development plan'}", ""]
    if missing:
        md.append(f"Assessor score missing for: {', '.join(missing)}\n")
    focus = sorted(rows, key=lambda r: r["final"])[:3]
    md += ["## Development plan (3 lowest capabilities)", "", "| Capability | Now | Target | Evidence to build | Action (next 90 days) | Support |", "|---|---|---|---|---|---|"]
    for r in focus:
        ev = next(c for c in fw["capabilities"] if c["name"] == r["capability"])
        md.append(f"| {r['capability']} | {r['final']:.1f} | {target} | {'; '.join(ev['evidence'])} | TODO: e.g. a stretch goal of those labs on a real use case | TODO: mentor |")
    if quiz and quiz["wrong"]:
        md += ["", "Quiz items to revisit: " + ", ".join(f"{w['id']} (Module {w['module']})" for w in quiz["wrong"])]
    slug = re.sub(r"\W+", "_", a.name)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
        ang = np.linspace(0, 2 * np.pi, len(rows), endpoint=False).tolist()
        fig = plt.figure(figsize=(7, 7))
        ax = fig.add_subplot(polar=True)
        for key, lab, style in (("final", "Final", "-"), ("baseline", "Module 1", "--")):
            vals = [r[key] or 0 for r in rows]
            ax.plot(ang + ang[:1], vals + vals[:1], style, label=lab)
            if key == "final":
                ax.fill(ang + ang[:1], vals + vals[:1], alpha=0.15)
        ax.plot(ang + ang[:1], [target] * (len(rows) + 1), ":", color="grey", label=f"Target {target}")
        ax.set_xticks(ang)
        ax.set_xticklabels([r["capability"].split(" (")[0].replace(" & ", " &\n") for r in rows], fontsize=7)
        ax.set_ylim(0, 4)
        ax.legend(loc="lower right", bbox_to_anchor=(1.15, -0.05))
        ax.set_title(f"FDE competencies — {a.name}")
        fig.tight_layout()
        fig.savefig(H / "output" / f"competency_radar_{slug}.png", dpi=120)
        md.insert(2, f"![radar](competency_radar_{slug}.png)\n")
    except ImportError:
        pass
    (H / "output").mkdir(exist_ok=True)
    out = H / "output" / f"competency_report_{slug}.md"
    out.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    print(f"\nWritten {out.relative_to(H)}")


if __name__ == "__main__":
    main()
