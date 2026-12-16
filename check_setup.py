"""Run this first:  python check_setup.py
Checks Python, packages and your LLM connection (Ollama, an OpenAI-compatible API, or mock)."""
import importlib
import json
import sys

from common import paths  # noqa: F401
from common import llm

ok = True
def line(status, msg):
    global ok
    ok &= status
    print(("  [OK]   " if status else "  [FAIL] ") + msg)

print("\nFDE Labs — setup check\n")
line(sys.version_info >= (3, 10), f"Python {sys.version.split()[0]} (need 3.10+)")
for pkg in ["pandas", "numpy", "pydantic", "pytest", "duckdb", "streamlit", "fastapi", "httpx", "pypdf", "openpyxl", "mcp", "opentelemetry.sdk", "yaml", "matplotlib", "pptx", "reportlab"]:
    try:
        importlib.import_module(pkg); line(True, f"package {pkg}")
    except ImportError:
        line(False, f"package {pkg} missing  ->  pip install -r requirements.txt")

print(f"\nLLM: {llm.describe()}")
try:
    r = llm.chat([{"role": "user", "content": "Reply with the single word: READY"}], max_tokens=10)
    line(True, f"chat works ({r.latency_ms} ms): {r.text.strip()[:40]!r}")
except Exception as e:
    line(False, f"chat failed: {e}")
try:
    v = llm.embed(["hello world"])[0]
    line(True, f"embeddings work (dimension {len(v)})")
except Exception as e:
    line(False, f"embeddings failed: {e}  ->  ollama pull {llm.EMBED_MODEL}")
try:
    tools = [{"type": "function", "function": {"name": "get_weather", "description": "Get the weather for a city",
              "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}}}]
    r = llm.chat([{"role": "user", "content": "What is the weather in Antwerp? Use the tool."}], tools=tools)
    line(bool(r.tool_calls), f"tool calling {'works: ' + json.dumps(r.tool_calls[0]['arguments']) if r.tool_calls else 'NOT returned — use a tool-capable model (e.g. qwen2.5:7b, llama3.1:8b)'}")
except Exception as e:
    line(False, f"tool calling failed: {e}")

print("\nAll good — you are ready for the labs.\n" if ok else "\nFix the [FAIL] lines above (see 00_LAB_SETUP.md).\n")
sys.exit(0 if ok else 1)
