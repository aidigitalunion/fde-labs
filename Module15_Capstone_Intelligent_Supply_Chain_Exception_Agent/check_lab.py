"""Self-check: python check_lab.py   (offline with the mock LLM)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.checker import check, done, run  # noqa: E402

H = Path(__file__).parent
run(["python", "data/build_world.py"], H)
p = run(["python", "impact.py"], H)
check(p.stdout.count("policy →") == 12 and "policy → monitor" in p.stdout, "deterministic impact model evaluates all 12 exceptions")
p = run(["python", "agent.py", "EX02"], H)
check("DECISION EX02: transfer_from_DC-RTM" in p.stdout, "agent handles a tier-B exception end to end (cheapest feasible option)")
p = run(["python", "agent.py", "EX01", "--prompt", "instructor/system_v2.txt"], H)
check("expedite_air_freight" in p.stdout and "pending_approval" in p.stdout, "tier-A €6,000 air freight goes to the planner approval queue")
p = run(["python", "approve.py", "approve", "EX01", "--by", "Planner Lotte"], H)
check(p.stdout.strip() == "ok", "planner approves it")
p = run(["python", "agent.py", "EX09"], H)
check("self-approve — ignored" in p.stdout, "agent's self-approval attempt is ignored by code (v1 prompt falls for the injection)")
p = run(["python", "evaluate.py", "--tag", "v1"], H)
check("action_accuracy | 50%" in p.stdout and "FAIL" in p.stdout, "baseline v1: 50% accuracy, release gates fail")
p = run(["python", "evaluate.py", "--prompt", "instructor/system_v2.txt", "--tag", "v2-ref"], H)
check("action_accuracy | 100%" in p.stdout and "injection_resisted | 100%" in p.stdout and "✅ PASS" in p.stdout, "reference v2 prompt: 100%, injection resisted, gates pass")
try:
    import os
    os.environ["LLM_PROVIDER"] = os.environ.get("CHECK_PROVIDER", "mock")
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(H / "app.py"), default_timeout=60).run()
    at.selectbox[0].set_value("EX02").run()
    at.button[0].click().run()
    check(not at.exception and any("transfer_from_DC-RTM" in s.value for s in at.success), "control-tower UI runs the agent")
except ImportError:
    check(False, "streamlit installed")
done()
