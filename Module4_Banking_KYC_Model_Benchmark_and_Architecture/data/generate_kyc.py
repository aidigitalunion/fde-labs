"""Generates 40 synthetic KYC onboarding documents with gold labels (data/kyc_cases.jsonl). Seed 11. All people are fictional."""
import json
import random
from datetime import date
from pathlib import Path

random.seed(11)
FIRST = ["Lena", "Pieter", "Amira", "Jonas", "Sofia", "Mehmet", "Elise", "Tomasz", "Nadia", "Lucas", "Ines", "Ravi", "Hanne", "Youssef", "Clara", "Bram"]
LAST = ["Vermeulen", "Dubois", "El Amrani", "Peeters", "Rossi", "Yilmaz", "Janssens", "Nowak", "Haddad", "Martin", "Silva", "Patel", "De Smet", "Benali", "Fischer", "Maes"]
NAT = ["Belgium", "France", "Netherlands", "Germany", "Italy", "Turkey", "Poland", "Morocco", "Portugal", "India"]
CITY = {"Belgium": ["Antwerp", "Ghent", "Brussels", "Turnhout"], "Netherlands": ["Rotterdam", "Utrecht"], "France": ["Lille", "Lyon"], "Germany": ["Cologne", "Aachen"]}
DOCS = ["passport", "national identity card", "residence permit"]
OCC = ["software engineer", "nurse", "restaurant owner", "student", "accountant", "import-export trader", "retired teacher", "real estate agent", "member of regional parliament"]
FUNDS = ["salary", "business income", "pension", "inheritance", "sale of property", "savings"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def fmt_date(d, style):
    return [d.strftime("%d/%m/%Y"), d.isoformat(), f"{d.day} {MONTHS[d.month - 1]} {d.year}", d.strftime("%d.%m.%Y")][style]


cases = []
for i in range(1, 41):
    name = f"{random.choice(FIRST)} {random.choice(LAST)}"
    dob = date(random.randint(1950, 2004), random.randint(1, 12), random.randint(1, 28))
    nat = random.choice(NAT)
    res = random.choice(list(CITY))
    city = random.choice(CITY[res])
    doc = random.choice(DOCS)
    num = f"{random.choice('ABCEHKLMNPRST')}{random.choice('ABCEHKLMNPRST')}{random.randint(1000000, 9999999)}"
    occ = random.choice(OCC)
    pep = occ == "member of regional parliament" or random.random() < 0.05
    funds = random.choice(FUNDS)
    style = i % 4
    noise = random.choice(["", "Applicant previously held an account at another bank. ", "Note: address updated in 2025. ", ""])
    pep_line = ("The applicant declares that he/she IS a politically exposed person (PEP)." if pep
                else "The applicant declares that he/she is NOT a politically exposed person.")
    text = (f"CUSTOMER ONBOARDING — PERSONAL ACCOUNT\nReference: KYC-2026-{i:04d}\n"
            f"Full name: {name}\nDate of birth: {fmt_date(dob, style)}\nNationality: {nat}\n"
            f"Identity document: {doc}, number {num}\nResidential address: {random.randint(1, 180)} Kerkstraat, {random.randint(1000, 9999)} {city}, {res}\n"
            f"Occupation: {occ}\nDeclared source of funds: {funds}\n{pep_line}\n{noise}Signed electronically.")
    gold = {"full_name": name, "date_of_birth": dob.isoformat(), "nationality": nat, "document_type": doc, "document_number": num,
            "city": city, "country_of_residence": res, "occupation": occ, "source_of_funds": funds, "is_pep": pep}
    cases.append({"id": f"KYC-{i:04d}", "text": text, "gold": gold})
out = Path(__file__).parent / "kyc_cases.jsonl"
out.write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in cases), encoding="utf-8")
print(f"written {out.name}: {len(cases)} cases")
