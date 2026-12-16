"""Instructor tool: runs check_lab.py of every module offline (mock LLM) and prints a summary.
  python run_all_checks.py            # all modules
  python run_all_checks.py 7 12       # only modules 7 and 12
Set CHECK_PROVIDER=ollama to run the checks against your real model instead (slow; real models can legitimately differ)."""
import re
import subprocess
import sys
import time
from pathlib import Path

H = Path(__file__).parent
mods = sorted((p for p in H.glob("Module*_*") if (p / "check_lab.py").exists()), key=lambda p: int(re.match(r"Module(\d+)", p.name).group(1)))
want = {int(x) for x in sys.argv[1:]}
rows, ok_all = [], True
for m in mods:
    n = int(re.match(r"Module(\d+)", m.name).group(1))
    if want and n not in want:
        continue
    t0 = time.time()
    p = subprocess.run([sys.executable, "check_lab.py"], cwd=m, capture_output=True, text=True, timeout=1800)
    last = (p.stdout.strip().splitlines() or ["(no output)"])[-1]
    ok = p.returncode == 0
    ok_all &= ok
    rows.append((m.name, ok, last, time.time() - t0))
    print(f"{'✅' if ok else '❌'} {m.name:<70} {last}  ({time.time() - t0:.0f}s)")
    if not ok:
        print("\n".join("     " + line for line in p.stdout.splitlines() if "FAIL" in line), p.stderr[-500:])
print(f"\n{sum(r[1] for r in rows)}/{len(rows)} labs pass their self-check.")
sys.exit(0 if ok_all else 1)
