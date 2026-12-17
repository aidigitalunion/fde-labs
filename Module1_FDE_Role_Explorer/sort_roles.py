"""Step 3: FDE or not? Sort 24 real activities to the role that owns them.

  python sort_roles.py                       # first run creates my_work/role_sort.csv for you to fill in
  python sort_roles.py --file data/example_role_sort.csv

Roles you can use: FDE, Solutions engineer, Consultant, Data scientist, Customer success, Product team
Result: output/role_sort_report.md
"""
import argparse
from collections import Counter
from pathlib import Path

from labkit import HERE, my_copy, read_csv, write

ROLES = ["FDE", "Solutions engineer", "Consultant", "Data scientist", "Customer success", "Product team"]
ALIASES = {"fde": "FDE", "forward deployed engineer": "FDE", "se": "Solutions engineer", "solutions engineer": "Solutions engineer",
           "solution engineer": "Solutions engineer", "presales": "Solutions engineer", "pre-sales": "Solutions engineer",
           "consultant": "Consultant", "data scientist": "Data scientist", "ds": "Data scientist",
           "customer success": "Customer success", "cs": "Customer success", "account manager": "Customer success",
           "product": "Product team", "product team": "Product team", "product engineer": "Product team"}


def norm(v: str) -> str:
    return ALIASES.get(v.strip().lower(), v.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file")
    a = ap.parse_args()
    path = Path(a.file) if a.file else my_copy("role_sort.csv", "role_sort.csv")
    if path is None:
        print("Roles you can use: " + ", ".join(ROLES))
        return
    ref = {r["id"]: r for r in read_csv(HERE / "data" / "activity_cards.csv")}
    mine = {r["id"]: norm(r.get("my_role", "")) for r in read_csv(path)}
    empty = [i for i, v in mine.items() if not v]
    if len(empty) == len(ref):
        print(f"{path.name} is still empty. Fill in the my_role column first. Roles: " + ", ".join(ROLES))
        return
    right, wrong = [], []
    for i, r in ref.items():
        (right if mine.get(i) == r["reference_role"] else wrong).append(i)
    pct = 100 * len(right) / len(ref)
    print(f"\nYou matched {len(right)}/{len(ref)} activities ({pct:.0f}%).")
    lines = ["# FDE or not? Role sort report", "", f"You matched **{len(right)}/{len(ref)}** activities ({pct:.0f}%).", "",
             "## Where you differ from the reference, and why", ""]
    if wrong:
        print("\nWhere you differ from the reference:")
    for i in wrong:
        r = ref[i]
        print(f"  {i} {r['activity']}\n     you: {mine.get(i) or '(empty)'}  ·  reference: {r['reference_role']}\n     why: {r['why']}")
        lines.append(f"- **{i}. {r['activity']}**  \n  You: {mine.get(i) or '(empty)'} · Reference: {r['reference_role']}  \n  {r['why']}")
    fde = [ref[i]["activity"] for i in ref if ref[i]["reference_role"] == "FDE"]
    dist = Counter(r["reference_role"] for r in ref.values())
    lines += ["", "## What the FDE activities have in common", "",
              f"{dist['FDE']} of {len(ref)} activities belong to the FDE. Read them as one list:", ""] + [f"- {x}" for x in fde] + [
              "", "**Pattern:** the FDE works after the deal, inside the customer's environment, and stays accountable until the solution runs, is used, creates value and can be handed over.",
              "", "## Your reflection", "", "1. Which activity surprised you most, and why?", "2. Write your own one-sentence definition of the FDE role:"]
    write("role_sort_report.md", "\n".join(lines))


if __name__ == "__main__":
    main()
