# Vendored copy of Labs/common/llm.py so this service is self-contained in its Docker image. Keep in sync.
"""Shared LLM client for all FDE labs — standard library only.

One function call works with three back ends, chosen by environment variables:

  LLM_PROVIDER=ollama   (default)  local open-weight models via Ollama  -> €0
  LLM_PROVIDER=openai             any OpenAI-compatible API (OpenRouter, Groq, Mistral,
                                   Together, a LiteLLM proxy, vLLM ...)  -> cents per lab
  LLM_PROVIDER=mock               deterministic offline stand-in, used for setup checks and CI

  LLM_MODEL        chat model         (default: qwen2.5:7b)
  LLM_EMBED_MODEL  embedding model    (default: nomic-embed-text)
  LLM_BASE_URL     API base URL       (default: http://localhost:11434/v1)
  LLM_API_KEY      API key            (not needed for Ollama)

Usage:
    from common.llm import chat, chat_json, embed
    r = chat([{"role": "user", "content": "Hello"}])
    print(r.text, r.usage, r.latency_ms)
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any

PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()
MODEL = os.getenv("LLM_MODEL", "qwen2.5:7b")
EMBED_MODEL = os.getenv("LLM_EMBED_MODEL", "nomic-embed-text")
BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1").rstrip("/")
API_KEY = os.getenv("LLM_API_KEY", "ollama")
TIMEOUT = float(os.getenv("LLM_TIMEOUT", "180"))


@dataclass
class LLMResponse:
    text: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)  # [{"id","name","arguments"(dict)}]
    usage: dict[str, int] = field(default_factory=lambda: {"input_tokens": 0, "output_tokens": 0})
    model: str = ""
    latency_ms: float = 0.0


class LLMError(RuntimeError):
    pass


# --------------------------------------------------------------------------- public API
def chat(messages: list[dict], model: str | None = None, temperature: float = 0.0, tools: list[dict] | None = None,
         json_mode: bool = False, max_tokens: int = 1200) -> LLMResponse:
    """messages: OpenAI-style [{"role": "system"|"user"|"assistant"|"tool", "content": ...}].
    tools: OpenAI-style [{"type":"function","function":{"name","description","parameters"}}]."""
    model = model or MODEL
    t0 = time.time()
    if PROVIDER == "mock":
        r = _mock_chat(messages, tools, json_mode)
    else:
        body: dict[str, Any] = {"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
        if tools:
            body["tools"] = tools
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        data = _post("/chat/completions", body)
        msg = data["choices"][0]["message"]
        calls = []
        for c in msg.get("tool_calls") or []:
            args = c["function"].get("arguments") or "{}"
            try:
                args = json.loads(args) if isinstance(args, str) else args
            except json.JSONDecodeError:
                args = {"_raw": args}
            calls.append({"id": c.get("id", f"call_{len(calls)}"), "name": c["function"]["name"], "arguments": args})
        u = data.get("usage") or {}
        r = LLMResponse(msg.get("content") or "", calls,
                        {"input_tokens": u.get("prompt_tokens", 0), "output_tokens": u.get("completion_tokens", 0)}, model)
    r.model = r.model or model
    r.latency_ms = round((time.time() - t0) * 1000, 1)
    return r


def chat_json(prompt: str, system: str = "Reply with valid JSON only.", model: str | None = None,
              schema_hint: dict | None = None, retries: int = 2) -> dict:
    """Ask for JSON and parse it robustly (strips code fences, retries with the parse error)."""
    content = prompt + (f"\n\nReturn JSON with exactly this shape:\n{json.dumps(schema_hint, indent=2)}" if schema_hint else "")
    messages = [{"role": "system", "content": system}, {"role": "user", "content": content}]
    last = ""
    for _ in range(retries + 1):
        r = chat(messages, model=model, json_mode=True)
        last = r.text
        try:
            return parse_json(r.text)
        except ValueError as e:
            messages += [{"role": "assistant", "content": r.text},
                         {"role": "user", "content": f"That was not valid JSON ({e}). Return ONLY the JSON object."}]
    raise LLMError(f"model did not return valid JSON: {last[:300]}")


def parse_json(text: str) -> dict:
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", t, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError as e:
                raise ValueError(str(e))
        raise ValueError("no JSON object found")


def embed(texts: list[str], model: str | None = None) -> list[list[float]]:
    if PROVIDER == "mock":
        return [_mock_vec(t) for t in texts]
    data = _post("/embeddings", {"model": model or EMBED_MODEL, "input": texts})
    return [d["embedding"] for d in sorted(data["data"], key=lambda d: d["index"])]


def cosine(a: list[float], b: list[float]) -> float:
    num = sum(x * y for x, y in zip(a, b))
    den = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)) or 1.0
    return num / den


def describe() -> str:
    return f"provider={PROVIDER} model={MODEL} embed={EMBED_MODEL} base={BASE_URL if PROVIDER != 'mock' else '-'}"


# --------------------------------------------------------------------------- HTTP
def _post(path: str, body: dict) -> dict:
    req = urllib.request.Request(BASE_URL + path, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            detail = e.read()[:400].decode(errors="ignore")
            if e.code in (429, 500, 502, 503) and attempt < 2:
                time.sleep(2 ** attempt)
                continue
            raise LLMError(f"HTTP {e.code} from {BASE_URL}{path}: {detail}") from None
        except urllib.error.URLError as e:
            raise LLMError(f"Cannot reach {BASE_URL} ({e.reason}). Is Ollama running? Try: ollama serve  "
                           f"— or set LLM_PROVIDER=mock to run offline.") from None
    raise LLMError("unreachable")


# --------------------------------------------------------------------------- mock
MOCK_HANDLERS: list = []  # labs may append callables(messages, tools, json_mode) -> LLMResponse | None


def _mock_vec(text: str, dims: int = 256) -> list[float]:
    v = [0.0] * dims
    for tok in re.findall(r"[a-z0-9]+", text.lower()):
        for g in [tok] + [tok[i:i + 3] for i in range(max(len(tok) - 2, 0))]:
            v[int(hashlib.md5(g.encode()).hexdigest(), 16) % dims] += 1.0
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def _mock_chat(messages, tools, json_mode) -> LLMResponse:
    for h in MOCK_HANDLERS:
        r = h(messages, tools, json_mode)
        if r is not None:
            return r
    last = next((m["content"] for m in reversed(messages) if m["role"] == "user" and isinstance(m.get("content"), str)), "")
    if tools and not any(m["role"] == "tool" for m in messages):
        words = set(re.findall(r"[a-z]+", last.lower()))
        tool = max(tools, key=lambda t: len(words & set(t["function"]["name"].split("_"))))["function"]
        caps = re.findall(r"\b[A-Z][A-Za-z0-9-]+\b", last) or ["x"]
        args = {p: (caps[-1] if spec.get("type", "string") == "string" else 1)
                for p, spec in tool.get("parameters", {}).get("properties", {}).items()
                if p in tool.get("parameters", {}).get("required", [])}
        return LLMResponse("", [{"id": "mock_call_1", "name": tool["name"], "arguments": args}], {"input_tokens": 50, "output_tokens": 20}, "mock")
    if tools:
        res = [m["content"] for m in messages if m["role"] == "tool"]
        return LLMResponse(f"[mock answer] Based on the tool results: {' | '.join(str(r)[:150] for r in res)}", [], {"input_tokens": 80, "output_tokens": 30}, "mock")
    if json_mode:
        # fill the requested shape with sentences from the prompt that share words with each key
        shape = {}
        m = re.search(r"exactly this shape:\n(\{.*\})", last, re.S)
        if m:
            try:
                shape = json.loads(m.group(1))
            except json.JSONDecodeError:
                shape = {}
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n", last) if 20 < len(s.strip()) < 240]
        out = {}
        for k, v in shape.items():
            words = set(re.findall(r"[a-z]{4,}", k.lower()))
            hits = [s for s in sents if words & set(re.findall(r"[a-z]{4,}", s.lower()))][:3] or sents[:2]
            if isinstance(v, dict):
                out[k] = {kk: (3 if isinstance(vv, (int, float)) else (hits[0] if hits else "n/a")) for kk, vv in v.items()}
            else:
                out[k] = hits if isinstance(v, list) else (3 if isinstance(v, (int, float)) and not isinstance(v, bool) else (v if isinstance(v, bool) else (hits[0] if hits else "n/a")))
        return LLMResponse(json.dumps(out or {"answer": sents[:1]}), [], {"input_tokens": len(last) // 4, "output_tokens": 60}, "mock")
    first = re.split(r"(?<=[.!?])\s", last.strip())[0][:200]
    return LLMResponse(f"[mock answer] {first}", [], {"input_tokens": len(last) // 4, "output_tokens": 30}, "mock")


# --------------------------------------------------------------------------- agent helpers
def assistant_message(resp: LLMResponse) -> dict:
    """The assistant turn to append after a tool-calling response (OpenAI format, accepted by Ollama too)."""
    msg: dict[str, Any] = {"role": "assistant", "content": resp.text or ""}
    if resp.tool_calls:
        msg["tool_calls"] = [{"id": c["id"], "type": "function",
                              "function": {"name": c["name"], "arguments": json.dumps(c["arguments"])}} for c in resp.tool_calls]
    return msg


def tool_message(call: dict, result: Any) -> dict:
    return {"role": "tool", "tool_call_id": call["id"], "name": call["name"],
            "content": result if isinstance(result, str) else json.dumps(result, ensure_ascii=False, default=str)}


def tool_spec(name: str, description: str, properties: dict, required: list[str] | None = None) -> dict:
    return {"type": "function", "function": {"name": name, "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required or list(properties)}}}
