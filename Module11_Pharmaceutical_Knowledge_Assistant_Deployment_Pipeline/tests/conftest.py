import os
import sys
from pathlib import Path

os.environ.setdefault("LLM_PROVIDER", "mock")     # tests never call a real model unless you ask (EVAL_PROVIDER, see test_eval_gate.py)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
