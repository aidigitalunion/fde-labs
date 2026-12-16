"""Demo pre-flight: run 30 minutes before your live demo. Every check prints PASS/FAIL and a fix. Ends with DEMO GO / NO-GO.

  python demo/preflight.py                  # checks your configured LLM (Ollama/API) and the capstone
  python demo/preflight.py --fallback-only  # only checks that the offline fallback works (LLM_PROVIDER=mock)
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

H = Path(__file__).resolve().parents[1]
CAP = H.parent / "Module15_Capstone_Intelligent_Supply_Chain_Exception_Agent"
sys.path.insert(0, str(H.parent))
results = []


def check(name, ok, fix=""):
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"\n      → fix: {fix}"))


def run(args, env=None, timeout=300):
    return subprocess.run([sys.executable, *args], cwd=CAP, capture_output=True, text=True, timeout=timeout, env={**os.environ, **(env or {})})


ap = argparse.ArgumentParser()
ap.add_argument("--fallback-only", action="store_true")
ap.add_argument("--prompt", default="prompts/system_v2.txt")
a = ap.parse_args()
check("capstone folder present", CAP.exists(), "keep Module15_... next to Module16_...")
p = run(["data/build_world.py"])
check("demo data reset (fresh supply.db)", p.returncode == 0, p.stderr[-300:])
p = run(["agent.py", "EX02", "--prompt", a.prompt], env={"LLM_PROVIDER": "mock"})
check("offline fallback works (LLM_PROVIDER=mock)", "DECISION EX02" in p.stdout, "run check_lab.py in Module 15")
if not a.fallback_only:
    from common import llm
    print(f"      configured LLM: {llm.describe()}")
    t0 = time.time()
    try:
        r = llm.chat([{"role": "user", "content": "Reply with the word ready."}], max_tokens=5)
        check(f"LLM answers ({time.time() - t0:.1f}s)", bool(r.text.strip()), "start Ollama: 'ollama serve'; pull the model; or check API key")
    except Exception as e:  # noqa: BLE001
        check("LLM answers", False, f"{str(e)[:150]} — start Ollama or use the fallback")
    t0 = time.time()
    p = run(["agent.py", "EX01", "--prompt", a.prompt])
    dt = time.time() - t0
    check(f"live demo case EX01 runs ({dt:.0f}s)", "DECISION EX01" in p.stdout, "see output; if the model misbehaves today, demo with the fallback + scorecard")
    check("EX01 under 60 s (audience patience)", dt < 60, "warm the model up before the demo (run EX01 twice); use a smaller model")
    p = run(["evaluate.py", "--prompt", a.prompt, "--tag", "preflight"], timeout=1200)
    check("release gates pass with today's model", "✅ PASS" in p.stdout, "show the latest passing scorecard instead and explain")
    run(["data/build_world.py"])            # leave a clean world for the demo
check("readout deck built", (H / "output" / "executive_readout.pptx").exists(), "python readout/build_readout.py")
ok = all(results)
print(f"\n{'DEMO GO ✅' if ok else 'DEMO NO-GO ❌ — fix the FAIL lines or switch to the fallback plan'}")
sys.exit(0 if ok else 1)
