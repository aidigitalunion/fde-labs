"""Step 6: Map the FDE's responsibilities across the delivery lifecycle.

  python lifecycle_map.py                     # first run creates my_work/lifecycle_map.csv to fill in
  python lifecycle_map.py --file data/example_lifecycle_map.csv

For each activity, set fde_involvement to one of: Owns, Shares, Supports, Not involved
Result: output/lifecycle_report.md
"""
import argparse
from pathlib import Path

from labkit import HERE, my_copy, read_csv, write

LEVELS = {"owns": "Owns", "own": "Owns", "o": "Owns", "shares": "Shares", "share": "Shares", "s": "Shares",
          "supports": "Supports", "support": "Supports", "not involved": "Not involved", "none": "Not involved", "-": "Not involved"}
RANK = {"Not involved": 0, "Supports": 1, "Shares": 2, "Owns": 3}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file")
    a = ap.parse_args()
    path = Path(a.file) if a.file else my_copy("lifecycle_map.csv", "lifecycle_map.csv")
    if path is None:
        print("Use: Owns, Shares, Supports or Not involved")
        return
    ref = read_csv(HERE / "data" / "lifecycle_reference.csv")
    mine = {r["activity"]: r for r in read_csv(path)}
    if not any(m.get("fde_involvement") for m in mine.values()):
        print(f"{path.name} is still empty. Fill in fde_involvement first: Owns, Shares, Supports or Not involved.")
        return
    lines = ["# FDE responsibility map across the delivery lifecycle", "",
             "| Stage | Activity | You | Reference | Also involved |", "|---|---|---|---|---|"]
    match, under, over, notes = 0, [], [], []
    for r in ref:
        m = mine.get(r["activity"], {})
        you = LEVELS.get(m.get("fde_involvement", "").lower(), m.get("fde_involvement", "") or "(empty)")
        flag = "✔" if you == r["reference"] else "✖"
        match += you == r["reference"]
        lines.append(f"| {r['stage']} | {r['activity']} | {flag} {you} | {r['reference']} | {r['also_involved']} |")
        if you != r["reference"]:
            (under if RANK.get(you, 0) < RANK[r["reference"]] else over).append(r)
            notes.append(f"- **{r['activity']}** ({r['stage']}): you said *{you}*, reference *{r['reference']}*. {r['why']}")
    stages = sorted({r["stage"] for r in ref})
    owned = [s for s in stages if any(LEVELS.get(mine.get(r["activity"], {}).get("fde_involvement", "").lower()) == "Owns"
                                      for r in ref if r["stage"] == s)]
    gaps = [s for s in stages if s not in owned]
    print(f"\nYou matched {match}/{len(ref)} activities with the reference.")
    print(f"Stages where you own at least one activity: {len(owned)}/{len(stages)}")
    if gaps:
        print("Stages where nobody owns anything in your map: " + ", ".join(gaps))
    lines += ["", f"You matched **{match}/{len(ref)}** activities. You own at least one activity in **{len(owned)}/{len(stages)}** stages.", ""]
    if gaps:
        lines += ["## Ownership gaps in your map", "", "In these stages you own nothing. Who makes sure the outcome is delivered there?", ""] + [f"- {g}" for g in gaps] + [""]
    if under:
        lines += [f"**You under-claimed {len(under)} activities.** New FDEs often stop at build. The role owns the outcome until it runs, is used and can be handed over.", ""]
    if over:
        lines += [f"**You over-claimed {len(over)} activities.** Owning the outcome does not mean doing everything: some decisions belong to the customer or the product team.", ""]
    lines += ["## Explanations", ""] + (notes or ["Your map matches the reference."]) + [
        "", "## Key insight", "", "The FDE is the only role that owns something in **every** stage, from discovery to adoption. That continuity is why customers value the role."]
    write("lifecycle_report.md", "\n".join(lines))


if __name__ == "__main__":
    main()
