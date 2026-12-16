"""Generates a release record (GxP-style evidence of WHAT was released, HOW it was tested, WHO approved).
  python scripts/release_record.py --version 1.0.0 --image sop-assistant:1.0.0 --approver "Q. A. Lead"
Writes output/release_record_<version>.md. In CI this is attached to the GitHub release.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

H = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--version", required=True)
ap.add_argument("--image", default="(not built)")
ap.add_argument("--approver", default="(pending)")
a = ap.parse_args()


def sh(cmd):
    try:
        return subprocess.run(cmd, cwd=H, capture_output=True, text=True, timeout=120).stdout.strip()
    except Exception:  # noqa: BLE001
        return ""


sha = os.getenv("GITHUB_SHA") or sh(["git", "rev-parse", "--short", "HEAD"]) or "local"
tests = sh([sys.executable, "-m", "pytest", "-q", "tests"]).splitlines()[-1:] or ["(not run)"]
scores = json.loads((H / "output/eval_scores.json").read_text()) if (H / "output/eval_scores.json").exists() else {}
sops = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()[:12] for p in sorted((H / "data/sops").glob("*.md"))}
md = [f"# Release record — SOP Assistant {a.version}", "",
      "| Item | Value |", "|---|---|",
      f"| Version | {a.version} |", f"| Git commit | {sha} |", f"| Container image | {a.image} |",
      f"| Built at (UTC) | {dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')} |",
      f"| Automated tests | {tests[0]} |", f"| Quality gate scores | {json.dumps(scores) or '(run pytest first)'} |",
      f"| Approved by | {a.approver} |", "",
      "## Knowledge content (SOP file hashes)", "", "| File | SHA-256 (12) |", "|---|---|", *(f"| {k} | {v} |" for k, v in sops.items()), "",
      "## Change description", "", "TODO: what changed and why (link the change request).", "",
      "## Rollback", "", "`kubectl -n sop-assistant rollout undo deployment/sop-assistant` — see templates/rollback_runbook.md"]
out = H / "output" / f"release_record_{a.version}.md"
out.parent.mkdir(exist_ok=True)
out.write_text("\n".join(md), encoding="utf-8")
print(f"written {out.relative_to(H)}")
