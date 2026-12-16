"""Simulates a period of service-desk traffic through the agent, optionally with an injected fault.

  python simulate_traffic.py --tag baseline                     # a normal day
  python simulate_traffic.py --tag incident --mystery           # 🎲 a hidden fault — diagnose it with the dashboard and traces
  python simulate_traffic.py --reveal                           # show which fault the last mystery run used (after your diagnosis!)
  python simulate_traffic.py --tag t1 --fault kb_outage         # a specific fault: latency | kb_outage | model_drift | cost_spike
"""
import argparse
import json
import os
import random
import time
from pathlib import Path

HERE = Path(__file__).parent
FAULTS = ["latency", "kb_outage", "model_drift", "cost_spike"]
ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="run")
ap.add_argument("--fault", default="none", choices=["none", *FAULTS])
ap.add_argument("--mystery", action="store_true")
ap.add_argument("--reveal", action="store_true")
ap.add_argument("--n", type=int, default=60, help="number of tickets")
a = ap.parse_args()
secret = HERE / "output" / ".mystery"
if a.reveal:
    print(f"The last mystery run used fault: {secret.read_text().strip() if secret.exists() else '(no mystery run yet)'}")
    raise SystemExit
fault = random.choice(FAULTS) if a.mystery else a.fault
if a.mystery:
    secret.parent.mkdir(exist_ok=True)
    secret.write_text(fault)
os.environ["AGENT_FAULT"] = fault
os.environ["AGENT_RUN_TAG"] = a.tag

import agent  # noqa: E402  (import after env is set)
import telemetry  # noqa: E402

tickets = [json.loads(line) for line in (HERE / "data" / "tickets.jsonl").read_text(encoding="utf-8").splitlines()][: a.n]
print(f"Run '{a.tag}': {len(tickets)} tickets · LLM {agent.llm.describe()} · fault: {'🎲 hidden' if a.mystery else fault}")
t0, failed = time.time(), 0
for i, t in enumerate(tickets, 1):
    out = agent.handle(t)
    failed += "error" in out
    if i % 20 == 0:
        print(f"  {i}/{len(tickets)} tickets · failed so far: {failed}")
telemetry.flush()
print(f"Done in {time.time() - t0:.1f}s. Now run:  python dashboard.py --tag {a.tag}")
