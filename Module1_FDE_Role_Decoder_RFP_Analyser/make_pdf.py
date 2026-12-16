"""Builds data/rfp_meerhoven_citizen_services.pdf from the Markdown source (real RFPs arrive as PDF)."""
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

HERE = Path(__file__).parent
src = (HERE / "data" / "rfp_meerhoven_citizen_services.md").read_text(encoding="utf-8")
ss = getSampleStyleSheet(); story = []
for line in src.splitlines():
    if line.startswith("# "): story.append(Paragraph(line[2:], ss["Title"]))
    elif line.startswith("## "): story.append(Paragraph(line[3:], ss["Heading2"]))
    elif line.strip(): story.append(Paragraph(line, ss["BodyText"])); story.append(Spacer(1, 6))
SimpleDocTemplate(str(HERE / "data" / "rfp_meerhoven_citizen_services.pdf"), pagesize=A4).build(story)
print("written data/rfp_meerhoven_citizen_services.pdf")
