"""Generates the synthetic guideline corpus for the lab. FICTIONAL CONTENT — NOT CLINICAL GUIDANCE.
Each document has front matter: id, title, version, effective, status (current|superseded), site, roles."""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

OUT = Path(__file__).parent / "guidelines"
DISCLAIMER = "Synthetic training document for the FDE course. Not clinical guidance."
D = [
 ("G01", "Blood transfusion observations", "3.0", "2026-03-01", "current", "all", "nurse,physician", {
   "Scope": "Applies to all adult inpatients receiving red cells, platelets or plasma.",
   "Observations": "Record temperature, pulse, blood pressure and respiratory rate before the transfusion starts, 15 minutes after the start of each unit, and within 60 minutes after the end of each unit.",
   "Suspected reaction": "Stop the transfusion immediately, keep the line open with saline, call the responsible physician and report via the incident system within 24 hours.",
   "Documentation": "Document the unit number, start and end times and all observations in the electronic record."}),
 ("G01", "Blood transfusion observations", "2.0", "2023-05-01", "superseded", "all", "nurse,physician", {
   "Scope": "Applies to adult inpatients receiving blood components.",
   "Observations": "Record vital signs before the transfusion and every 30 minutes during each unit.",
   "Suspected reaction": "Slow the transfusion and inform the physician."}),
 ("G02", "Insulin administration on wards", "4.1", "2025-11-15", "current", "all", "nurse,physician,pharmacist", {
   "Double check": "Insulin is a high-alert medicine. Every dose requires an independent double check by a second registered nurse before administration.",
   "Timing": "Rapid-acting insulin is given within 15 minutes before a meal. If the meal is delayed, hold the dose and inform the physician.",
   "Hypoglycaemia": "If capillary glucose is below 4 mmol/L, follow the hypoglycaemia protocol G03 and recheck glucose after 15 minutes.",
   "Storage": "Opened insulin pens are labelled with the opening date and discarded after 28 days."}),
 ("G03", "Hypoglycaemia management in adults", "2.2", "2025-06-01", "current", "all", "nurse,physician", {
   "Recognition": "Hypoglycaemia is a capillary glucose below 4 mmol/L, with or without symptoms such as sweating, confusion or tremor.",
   "Conscious patient": "Give 15 to 20 grams of fast-acting carbohydrate and recheck glucose after 15 minutes. Repeat up to three times.",
   "Unconscious patient": "Call the emergency team, place the patient in the recovery position and follow the physician's orders for intravenous glucose.",
   "After recovery": "Give a longer-acting carbohydrate snack and review the insulin plan with the physician."}),
 ("G04", "Sepsis screening and escalation", "5.0", "2026-01-10", "current", "all", "nurse,physician", {
   "Screening": "Screen every adult patient with a suspected infection using the early warning score. A score of 5 or more, or any single parameter scoring 3, triggers sepsis screening.",
   "Escalation": "If sepsis is suspected, inform the physician immediately and start the sepsis bundle within one hour: blood cultures, lactate, antibiotics as prescribed, fluids and urine output monitoring.",
   "Reassessment": "Repeat the early warning score every 30 minutes until the patient is stable."}),
 ("G05", "Falls prevention", "3.4", "2025-09-01", "current", "Antwerp", "nurse", {
   "Assessment": "Complete the falls risk assessment within 6 hours of admission and after every transfer or fall.",
   "Interventions": "For high-risk patients: low bed, call bell within reach, non-slip socks, and hourly rounding during the night.",
   "After a fall": "Do not move the patient until checked for injury. Inform the physician and complete an incident report."}),
 ("G05", "Falls prevention", "3.4-GH", "2025-10-01", "current", "Ghent", "nurse", {
   "Assessment": "Complete the falls risk assessment within 4 hours of admission and after every transfer or fall.",
   "Interventions": "For high-risk patients: bed sensor alarm, low bed, call bell within reach and rounding every two hours during the night.",
   "After a fall": "Do not move the patient until checked for injury. Inform the physician and the night coordinator, and complete an incident report."}),
 ("G06", "Pressure ulcer prevention", "2.0", "2024-12-01", "current", "all", "nurse", {
   "Risk assessment": "Use the Braden scale within 8 hours of admission and daily afterwards.",
   "Repositioning": "Patients at high risk are repositioned at least every 2 hours, or every 4 hours on a pressure-redistributing mattress.",
   "Skin inspection": "Inspect heels, sacrum and other bony prominences at every repositioning and document findings."}),
 ("G07", "Restricted antimicrobials approval", "1.3", "2025-04-01", "current", "all", "pharmacist,physician", {
   "Restricted list": "Carbapenems, linezolid and daptomycin are restricted antimicrobials.",
   "Approval": "Restricted antimicrobials require approval by the antimicrobial stewardship pharmacist or an infectious diseases physician within 24 hours of the first dose.",
   "Review": "All restricted antimicrobials are reviewed at 72 hours for de-escalation."}),
 ("G08", "Controlled drugs register audit", "2.1", "2025-02-01", "current", "all", "pharmacist", {
   "Frequency": "The ward controlled drugs register is audited by pharmacy every month and after any discrepancy.",
   "Discrepancy": "Any discrepancy is reported to the chief pharmacist within 24 hours and investigated within 7 days."}),
 ("G09", "Procedural sedation outside theatre", "1.0", "2025-08-01", "current", "all", "physician", {
   "Requirements": "Procedural sedation requires a second clinician trained in airway management, continuous pulse oximetry and capnography.",
   "Fasting": "Follow the local fasting policy; urgent procedures require a documented risk-benefit decision.",
   "Recovery": "Monitor until the patient meets discharge criteria on the sedation recovery score."}),
 ("G10", "Hand hygiene", "6.0", "2024-01-01", "current", "all", "nurse,physician,pharmacist", {
   "Five moments": "Clean hands before patient contact, before an aseptic task, after body fluid exposure risk, after patient contact and after touching patient surroundings.",
   "Product": "Use alcohol-based hand rub unless hands are visibly soiled or after caring for patients with C. difficile, then wash with soap and water."}),
 ("G11", "Visitor policy", "2.0", "2026-02-01", "current", "all", "nurse,physician,pharmacist,visitor_desk", {
   "Visiting hours": "General wards welcome visitors from 11:00 to 20:00. Intensive care allows two visitors at a time.",
   "Infection control": "Visitors with symptoms of respiratory infection are asked to postpone their visit."}),
 ("G12", "Medication reconciliation at admission", "1.5", "2025-07-01", "current", "all", "pharmacist,physician,nurse", {
   "Timing": "Medication reconciliation is completed within 24 hours of admission.",
   "Sources": "Use at least two sources: the patient or carer, the GP record, the pharmacy record or the patient's own medicines.",
   "Responsibility": "The pharmacist or pharmacy technician documents the best possible medication history; the physician reviews discrepancies."}),
 ("G13", "Post-operative observations", "2.3", "2025-05-01", "current", "all", "nurse,physician", {
   "Frequency": "After surgery, record observations every 15 minutes for the first hour, every 30 minutes for the next two hours, then hourly for four hours.",
   "Escalation": "Escalate to the surgical team if the early warning score is 5 or more or if pain is uncontrolled."}),
 ("G14", "Paediatric early warning score", "1.2", "2025-03-01", "current", "all", "nurse,physician", {
   "Use": "Use the age-specific paediatric early warning chart for all children under 16 years.",
   "Escalation": "A score of 4 or more requires review by the paediatric registrar within 30 minutes. Dosing questions go to the paediatric pharmacist."}),
 ("G15", "Insulin pump patients", "1.0", "2025-12-01", "current", "all", "nurse,physician", {
   "Self-management": "Patients who are alert and competent may continue to manage their own insulin pump after a documented assessment.",
   "Suspension": "Suspend the pump and start a variable-rate intravenous insulin infusion if the patient becomes drowsy or nil by mouth for more than one meal."}),
 ("G16", "Glucose meter quality control", "3.0", "2024-06-01", "current", "all", "nurse", {
   "Daily check": "Run a quality control test on every ward glucose meter once every 24 hours and after dropping the meter.",
   "Failure": "If a control test fails, remove the meter from use and contact the point-of-care testing team."}),
 ("G17", "Patient identification", "4.0", "2025-01-15", "current", "all", "nurse,physician,pharmacist", {
   "Two identifiers": "Use at least two identifiers — full name and date of birth — before every medication, transfusion, sample or procedure.",
   "Wristband": "Every inpatient wears an identification wristband; replace it immediately if illegible."}),
 ("G18", "Blood sampling and labelling", "2.0", "2024-09-01", "current", "all", "nurse,physician", {
   "Labelling": "Label blood samples at the bedside immediately after collection, never in advance.",
   "Transfusion samples": "Group and screen samples require a separate collection time and the collector's signature."}),
 ("G19", "Antibiotic intravenous to oral switch", "1.1", "2025-10-01", "current", "all", "pharmacist,physician", {
   "Criteria": "Consider switching from intravenous to oral antibiotics at 48 hours if the patient is clinically improving, afebrile for 24 hours and able to swallow.",
   "Exclusions": "Do not switch in endocarditis, meningitis or neutropenic sepsis without infectious diseases advice."}),
 ("G20", "Sharps and needlestick injuries", "2.4", "2025-02-15", "current", "all", "nurse,physician,pharmacist", {
   "Immediate action": "Encourage bleeding, wash with soap and running water, do not scrub, and report to occupational health within one hour.",
   "Disposal": "Dispose of sharps immediately at the point of use in a sharps container that is no more than three-quarters full."}),

]

OUT.mkdir(parents=True, exist_ok=True)
for f in OUT.glob("*"):
    f.unlink()
ss = getSampleStyleSheet()
for gid, title, ver, eff, status, site, roles, sections in D:
    name = f"{gid}_v{ver}_{site}".replace(".", "-")
    fm = f"---\nid: {gid}\ntitle: {title}\nversion: {ver}\neffective: {eff}\nstatus: {status}\nsite: {site}\nroles: {roles}\n---\n"
    body = f"# {title}\n_{DISCLAIMER}_\n\n" + "\n\n".join(f"## {h}\n{t}" for h, t in sections.items())
    if gid in ("G04", "G06", "G09"):  # some guidelines arrive as PDF only (front matter on page 1)
        story = [Paragraph(line, ss["BodyText"]) for line in fm.strip().splitlines()] + [Spacer(1, 8), Paragraph(title, ss["Title"])]
        for h, t in sections.items():
            story += [Paragraph(h, ss["Heading2"]), Paragraph(t, ss["BodyText"])]
        SimpleDocTemplate(str(OUT / f"{name}.pdf"), pagesize=A4).build(story)
    else:
        (OUT / f"{name}.md").write_text(fm + body, encoding="utf-8")
print(f"written {len(D)} guideline documents to {OUT.name}/")
