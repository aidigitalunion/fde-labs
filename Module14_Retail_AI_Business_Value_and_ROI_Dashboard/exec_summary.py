"""LLM writes the CFO executive summary from the computed numbers — then CODE fact-checks every number in the text.

  python value_model.py          # first: computes output/value_numbers.json
  python exec_summary.py         # → output/exec_summary.md  (+ fact-check result)

Rule: the model may phrase, never calculate. Any number in the text that is not in the approved set (or a rounding of it) is flagged.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import llm  # noqa: E402

H = Path(__file__).parent
PROMPT = """Write an executive summary (max 150 words) for the CFO of Kempen Fresh about the AI replenishment pilot.
Use ONLY these numbers, rounded as you like, and no other numbers:
{facts}
Structure: result in one sentence; what drives the value; the main risk (largest sensitivity); a recommendation with one condition."""


def approved_numbers(v: dict) -> dict[str, float]:
    e = v["effects"]
    return {"NPV (EUR)": v["npv"], "ROI (%)": v["roi"] * 100, "payback (months)": v["payback_months"] or 0,
            "benefit per year at full run-rate (EUR)": v["benefit_full_year"], "run cost per year (EUR)": v["run_cost_year"],
            "one-off investment (EUR)": v["one_off"], "lost sales reduction per store per week (EUR)": -e["lost_sales_eur"],
            "waste reduction per store per week (EUR)": -e["waste_eur"], "ordering hours saved per store per week": -e["ordering_hours"],
            "stock-out reduction (percentage points)": -e["stockout_rate"] * 100, "pilot stores": 12, "control stores": 28, "pilot weeks": 12,
            "stores in rollout": 120, "horizon (years)": 3}


def numbers_in(text: str) -> list[tuple[str, float]]:
    out = []
    for m in re.finditer(r"€?\s?(\d[\d,.]*)\s?(million\b|m\b|M\b|k\b|K\b|%)?", text):
        raw, unit = m.group(1).rstrip(".,"), (m.group(2) or "").lower()
        try:
            val = float(raw.replace(",", ""))
        except ValueError:
            continue
        val *= 1e6 if unit in ("m", "million") else 1e3 if unit == "k" else 1
        out.append((m.group(0).strip(), val))
    return out


def fact_check(text: str, approved: dict) -> list[str]:
    vals = [abs(v) for v in approved.values()] + [2026, 30, 150, 1, 2, 3, 4, 5]   # incidental numbers: year, ±30 % sensitivity, small counts ("wave 1")
    bad = []
    for shown, val in numbers_in(text):
        if not any(abs(val - a) <= max(0.06 * abs(a), 0.051) for a in vals):
            bad.append(shown)
    return bad


def _mock(messages, tools, json_mode):
    u = messages[-1]["content"] if messages else ""
    if "executive summary" not in u or "Kempen Fresh" not in u:
        return None
    f = dict(re.findall(r"- (.+?): ([-\d.]+)", u))
    g = lambda k: float(f[k])
    return llm.LLMResponse(
        f"The 12-store pilot shows a real effect: about €{g('waste reduction per store per week (EUR)'):.0f} less fresh waste and "
        f"€{g('lost sales reduction per store per week (EUR)'):.0f} fewer lost sales per store per week. Rolled out to 120 stores the 3-year NPV is "
        f"€{g('NPV (EUR)') / 1e6:.1f} million (ROI {g('ROI (%)'):.0f}%, payback {g('payback (months)'):.0f} months). Store teams would also free up "
        f"about 25,000 hours a year. The main risk is the waste effect: if it is 30% lower, NPV turns negative. Recommendation: roll out in two waves, "
        f"with a go/no-go after wave 1 on measured waste reduction.", [], {"input_tokens": 400, "output_tokens": 150}, "mock")


if llm.PROVIDER == "mock":
    llm.MOCK_HANDLERS.append(_mock)

if __name__ == "__main__":
    v = json.loads((H / "output" / "value_numbers.json").read_text(encoding="utf-8"))
    if v["method"] != "diff_in_diff":
        sys.exit(f"value_numbers.json was computed with '{v['method']}'. Re-run: python value_model.py")
    ap = approved_numbers(v)
    text = llm.chat([{"role": "user", "content": PROMPT.format(facts="\n".join(f"- {k}: {round(x, 2)}" for k, x in ap.items()))}], temperature=0.2).text.strip()
    bad = fact_check(text, ap)
    md = ["# Executive summary — draft (AI-written, fact-checked)", "", text, "", "---", "",
          "**Fact-check:** " + ("✅ every number traces to the value model." if not bad else f"❌ numbers NOT in the value model: {', '.join(bad)} — fix before sending.")]
    (H / "output" / "exec_summary.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
