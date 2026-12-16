"""Tiny helper used by every lab's check_lab.py: runs commands offline (mock LLM) and checks outputs."""
import os
import subprocess
import sys
from pathlib import Path

PASS, FAIL = "\033[32m[PASS]\033[0m", "\033[31m[FAIL]\033[0m"
results: list[bool] = []


def run(cmd: list[str], cwd: Path, env_extra: dict | None = None, timeout: int = 300, expect_code: int | None = 0) -> subprocess.CompletedProcess:
    env = {**os.environ, "LLM_PROVIDER": os.environ.get("CHECK_PROVIDER", "mock"), "PYTHONIOENCODING": "utf-8", **(env_extra or {})}
    p = subprocess.run([sys.executable if c == "python" else c for c in cmd], cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    ok = expect_code is None or p.returncode == expect_code
    check(ok, "ran: " + " ".join(cmd), p.stdout[-800:] + p.stderr[-1500:] if not ok else "")
    return p


def check(cond: bool, msg: str, detail: str = ""):
    results.append(bool(cond))
    print(f"{PASS if cond else FAIL} {msg}")
    if not cond and detail:
        print("       " + detail.replace("\n", "\n       "))


def done():
    n, ok = len(results), sum(results)
    print(f"\n{ok}/{n} checks passed" + (" — lab works end to end." if ok == n else " — see [FAIL] lines."))
    sys.exit(0 if ok == n else 1)
