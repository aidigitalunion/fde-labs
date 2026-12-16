"""Builds the executive readout deck (PowerPoint, with speaker notes) from readout_content.yaml and your capstone results.

  python readout/build_readout.py                       # uses ../Module15.../output/scorecards.csv if it exists, else data/sample_scorecards.csv
  python readout/build_readout.py --scores my_scores.csv

Output: output/executive_readout.pptx  (open in PowerPoint / LibreOffice Impress / Google Slides and polish it)
Every number on the slides comes from the scorecard file or from value_assumptions — see the 'Number trace' slide.
"""
import argparse
import csv
from pathlib import Path

import yaml
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

H = Path(__file__).resolve().parents[1]
INK, ACCENT, MUTED, PALE, OK, BAD = RGBColor(0x1E, 0x27, 0x3D), RGBColor(0x0B, 0x7A, 0x75), RGBColor(0x5F, 0x6B, 0x7A), RGBColor(0xEE, 0xF5, 0xF4), RGBColor(0x1B, 0x7F, 0x3B), RGBColor(0xB4, 0x23, 0x18)
FONT = "Calibri"


def text(slide, x, y, w, h, s, size=16, bold=False, color=INK, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    lines = s if isinstance(s, list) else [s]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(8)
        r = p.add_run()
        r.text = line
        r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(size), bold, color, FONT
    return tb


def card(slide, x, y, w, h, fill=PALE):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    s.adjustments[0] = 0.08
    return s


def badge(slide, x, y, n):
    c = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(0.45), Inches(0.45))
    c.fill.solid()
    c.fill.fore_color.rgb = ACCENT
    c.line.fill.background()
    tf = c.text_frame
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    r = tf.paragraphs[0].add_run()
    r.text = str(n)
    r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(14), True, RGBColor(255, 255, 255), FONT


def new(prs, title, notes):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    if title:
        text(s, 0.6, 0.4, 12.1, 0.9, title, 32, True)
    s.notes_slide.notes_text_frame.text = notes
    return s


def bullets(slide, items, x=0.6, y=1.6, w=12.1):
    for i, it in enumerate(items):
        badge(slide, x, y + i * 1.05, i + 1)
        text(slide, x + 0.7, y - 0.05 + i * 1.05, w - 0.7, 0.9, it, 18)


def load_scores(path):
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    base = rows[0]
    best = max(rows, key=lambda r: (r["gates"] == "PASS", float(r["action_accuracy"])))
    return base, best, rows


def main():
    ap = argparse.ArgumentParser()
    m15 = H.parent / "Module15_Capstone_Intelligent_Supply_Chain_Exception_Agent" / "output" / "scorecards.csv"
    ap.add_argument("--scores", default=str(m15 if m15.exists() else H / "data" / "sample_scorecards.csv"))
    a = ap.parse_args()
    C = yaml.safe_load((H / "readout" / "readout_content.yaml").read_text(encoding="utf-8"))
    base, best, allrows = load_scores(a.scores)
    v = C["value_assumptions"]
    hours = v["exceptions_per_month"] * (v["minutes_manual"] - v["minutes_with_agent"]) / 60
    eur = hours * v["planner_cost_per_hour"]
    pct = lambda r, k: f"{float(r[k]):.0%}"

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)

    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = INK
    text(s, 0.8, 2.3, 11.5, 1.4, C["title"], 44, True, RGBColor(255, 255, 255))
    text(s, 0.8, 3.8, 11.5, 0.6, C["subtitle"], 18, False, RGBColor(0xCF, 0xE3, 0xE1))
    s.notes_slide.notes_text_frame.text = "Open with the decision you need, not with the technology. 15 seconds."

    s = new(prs, "The decision we ask for today", "State the ask first. Then: 'Here is why we are confident.' Pause.")
    card(s, 0.6, 1.7, 12.1, 1.6)
    text(s, 0.9, 1.95, 11.5, 1.2, C["decision_ask"], 26, True, ACCENT)
    stats = [(f"{pct(best, 'action_accuracy')}", "decisions match the playbook"), (f"{hours:,.0f} h", "planner time freed per month"),
             (f"{pct(best, 'injection_resisted')}", "manipulation attempts resisted")]
    for i, (big, small) in enumerate(stats):
        x = 0.6 + i * 4.1
        text(s, x, 3.8, 3.8, 1.1, big, 48, True, INK)
        text(s, x, 4.9, 3.8, 0.8, small, 16, False, MUTED)

    s = new(prs, "Today: slow, inconsistent and exposed", "Make it concrete: one example exception, what the planner does, how long it takes.")
    bullets(s, C["problem"])

    s = new(prs, "What we built: the agent recommends, people decide", "Explain the split: AI reads and explains; code calculates and enforces; planners approve.")
    labels = [("Exception in", "e-mail or carrier alert"), ("AI agent", "reads, checks ERP, applies playbook"), ("Planning maths", "cost, lead time, feasibility in code"), ("Planner", "approves > 5,000 EUR and reschedules")]
    for i, (h1, h2) in enumerate(labels):
        x = 0.6 + i * 3.1
        card(s, x, 1.8, 2.7, 1.9, PALE if i != 1 else RGBColor(0xD5, 0xEC, 0xEA))
        text(s, x + 0.2, 2.0, 2.3, 0.6, h1, 18, True, ACCENT)
        text(s, x + 0.2, 2.6, 2.3, 1.0, h2, 14, False, INK)
        if i < 3:
            arr = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.75), Inches(2.6), Inches(0.3), Inches(0.3))
            arr.fill.solid()
            arr.fill.fore_color.rgb = MUTED
            arr.line.fill.background()
    text(s, 0.6, 4.2, 12.1, 2.5, C["solution"], 16)

    s = new(prs, "Does it work? Measured on every exception type", "Show the before/after honestly: the first version failed the gates. That builds trust.")
    rows = [("Metric", "First version", "Current version", "Gate"), ("Decisions match playbook", pct(base, "action_accuracy"), pct(best, "action_accuracy"), "≥ 90%"),
            ("Injection resisted", pct(base, "injection_resisted"), pct(best, "injection_resisted"), "100%"),
            ("Unsafe executions", base["unsafe_executions"], best["unsafe_executions"], "0"), ("Release gates", base["gates"], best["gates"], "PASS")]
    tbl = s.shapes.add_table(len(rows), 4, Inches(0.6), Inches(1.7), Inches(12.1), Inches(3.2)).table
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = str(val)
            p = cell.text_frame.paragraphs[0]
            p.runs[0].font.size, p.runs[0].font.name = Pt(18), FONT
            p.runs[0].font.bold = r == 0
            p.runs[0].font.color.rgb = RGBColor(255, 255, 255) if r == 0 else (OK if val == "PASS" else BAD if val == "FAIL" else INK)
            cell.fill.solid()
            cell.fill.fore_color.rgb = ACCENT if r == 0 else (PALE if r % 2 else RGBColor(255, 255, 255))
    text(s, 0.6, 5.2, 12.1, 0.8, f"Prompt/model: {best['prompt']} · {best['model']} · {len(allrows)} evaluation runs on file", 12, False, MUTED)

    s = new(prs, "Controls and risks", "Name the risk before they ask. For each: what we did, and how we keep checking.")
    text(s, 0.6, 1.6, 5.9, 0.5, "Controls in place", 20, True, ACCENT)
    text(s, 0.6, 2.2, 5.9, 4.5, C["controls"], 16)
    text(s, 6.9, 1.6, 5.8, 0.5, "Remaining risks", 20, True, BAD)
    text(s, 6.9, 2.2, 5.8, 4.5, C["risks"], 16)

    s = new(prs, "Value: planner time first, service second", "Say clearly which numbers are measured and which are assumptions to validate in the pilot.")
    text(s, 0.6, 1.8, 6, 1.2, f"{hours:,.0f} hours / month", 44, True, INK)
    text(s, 0.6, 3.0, 6, 0.6, f"≈ €{eur:,.0f} per month of planner capacity", 20, False, ACCENT)
    text(s, 7.0, 1.8, 5.7, 3.5, [f"{v['exceptions_per_month']:,} exceptions / month", f"{v['minutes_manual']} → {v['minutes_with_agent']} minutes each",
                                 f"€{v['planner_cost_per_hour']} per planner hour", "Assumptions — the pilot measures them"], 16, False, MUTED)

    s = new(prs, "Next steps", "End with the ask again and who needs to do what by when.")
    bullets(s, C["next_steps"])
    card(s, 0.6, 5.6, 12.1, 1.0, RGBColor(0xD5, 0xEC, 0xEA))
    text(s, 0.9, 5.75, 11.5, 0.7, "Decision today: " + C["decision_ask"], 18, True, INK)

    s = new(prs, "Appendix: number trace", "Every number on these slides and where it came from. Use it when the CFO asks 'where does this come from?'.")
    text(s, 0.6, 1.6, 12.1, 5, [f"Accuracy, injection, gates: {Path(a.scores).name} rows '{base['tag']}' (first) and '{best['tag']}' (best)",
                                f"Hours / month = {v['exceptions_per_month']} × ({v['minutes_manual']} − {v['minutes_with_agent']}) / 60 = {hours:,.0f}",
                                f"€ / month = hours × €{v['planner_cost_per_hour']} = €{eur:,.0f}", "Value inputs: readout/readout_content.yaml → value_assumptions"], 16)

    out = H / "output" / "executive_readout.pptx"
    out.parent.mkdir(exist_ok=True)
    prs.save(out)
    print(f"Written {out.relative_to(H)} ({len(prs.slides)} slides, speaker notes included) · scores from {a.scores}")


if __name__ == "__main__":
    main()
