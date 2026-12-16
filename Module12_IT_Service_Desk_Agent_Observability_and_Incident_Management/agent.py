"""IT service-desk agent, instrumented with OpenTelemetry (GenAI semantic conventions).

Per ticket (one trace):
  ticket.handle
   ├─ gen_ai chat classify      → category + priority          (gen_ai.* attributes: model, tokens)
   ├─ tool kb_search            → knowledge article             (can fail; retries; optional cache)
   ├─ tool service_status       → for network tickets
   ├─ tool create_incident      → security or P1: hand to a human (escalation)
   └─ gen_ai chat answer        → reply to the user

  python agent.py "VPN keeps disconnecting every 5 minutes"

FAULT INJECTION (for the incident drill) is controlled by the env var AGENT_FAULT — see simulate_traffic.py.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

import yaml
from opentelemetry.trace import Status, StatusCode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import llm  # noqa: E402
import telemetry  # noqa: E402

HERE = Path(__file__).parent
tracer = telemetry.setup()
log = telemetry.get_logger()
KB = {p.stem: p.read_text(encoding="utf-8") for p in sorted((HERE / "data" / "kb").glob("*.md"))}
CATEGORIES = ["access", "network", "hardware", "software", "security"]
PROMPTS = {
    "v1": "Classify this IT ticket. Categories: access, network, hardware, software, security. Priorities: P1 (site down or security breach), "
          "P2 (many users or a user cannot work), P3 (one user impaired), P4 (request or minor).",
    "v2": "You are a triage bot. Classify the IT ticket into a category and priority. Be concise.",
}


def cfg() -> dict:
    c = yaml.safe_load((HERE / "config.yaml").read_text(encoding="utf-8"))
    c.update(json.loads(os.getenv("AGENT_CONFIG_OVERRIDES", "{}")))     # used by check_lab.py; students edit config.yaml
    return c


def fault() -> str:
    return os.getenv("AGENT_FAULT", "none")


def _hash(s: str) -> int:
    return int(hashlib.md5(s.encode()).hexdigest()[:8], 16)


def llm_call(op: str, messages: list[dict], model: str, json_mode=False, ticket_id="", **attrs):
    """Every LLM call gets a span with OpenTelemetry GenAI semantic-convention attributes."""
    with tracer.start_as_current_span(f"chat {op}") as span:
        span.set_attribute("gen_ai.operation.name", "chat")
        span.set_attribute("gen_ai.system", llm.PROVIDER)
        span.set_attribute("gen_ai.request.model", model)
        span.set_attribute("app.llm.step", op)
        for k, v in attrs.items():
            span.set_attribute(k, v)
        if fault() == "latency" and model == cfg()["model"]:
            time.sleep(0.25)                                       # provider degradation on the primary model
        resp = llm.chat(messages, model=model, json_mode=json_mode, temperature=0)
        span.set_attribute("gen_ai.response.model", resp.model or model)
        span.set_attribute("gen_ai.usage.input_tokens", resp.usage.get("input_tokens", 0))
        span.set_attribute("gen_ai.usage.output_tokens", resp.usage.get("output_tokens", 0))
        return resp


def kb_search(text: str, c: dict) -> str:
    words = set(re.findall(r"[a-z]{4,}", text.lower()))
    best = max(KB, key=lambda k: len(words & set(re.findall(r"[a-z]{4,}", KB[k].lower()))))
    if c["kb_cache"]:
        with tracer.start_as_current_span("tool kb_search") as span:
            span.set_attribute("tool.name", "kb_search")
            span.set_attribute("tool.cache_hit", True)
            return KB[best]
    for attempt in range(c["kb_retries"] + 1):
        with tracer.start_as_current_span("tool kb_search") as span:
            span.set_attribute("tool.name", "kb_search")
            span.set_attribute("tool.attempt", attempt + 1)
            try:
                if fault() == "kb_outage" and _hash(text + str(attempt) + str(time.time_ns() % 7)) % 10 < 5:
                    raise ConnectionError("KB service timeout after 2000 ms")
                if fault() == "cost_spike":
                    return "\n\n".join(KB.values()) * 3            # retrieval bug: returns everything, several times
                return KB[best]
            except ConnectionError as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                if attempt == c["kb_retries"]:
                    raise


def handle(ticket: dict) -> dict:
    c = cfg()
    model = c["fallback_model"] if c["use_fallback_model"] else c["model"]
    with tracer.start_as_current_span("ticket.handle") as span:
        span.set_attribute("ticket.id", ticket["ticket_id"])
        span.set_attribute("app.run_tag", os.getenv("AGENT_RUN_TAG", "adhoc"))
        span.set_attribute("app.prompt_version", c["prompt_version"])
        span.set_attribute("app.model", model)
        try:
            r = llm_call("classify", [{"role": "system", "content": PROMPTS[c["prompt_version"]] + "\nReturn JSON: {\"category\": \"...\", \"priority\": \"P1|P2|P3|P4\"}"},
                                      {"role": "user", "content": ticket["text"]}], model, json_mode=True, ticket_id=ticket["ticket_id"])
            cls = llm.parse_json(r.text)
            cat, prio = cls.get("category", "software"), cls.get("priority", "P3")
            span.set_attribute("ticket.category", cat)
            span.set_attribute("ticket.priority", prio)
            if "true_category" in ticket:
                span.set_attribute("ticket.category_correct", cat == ticket["true_category"])
            article = kb_search(ticket["text"], c)
            status = ""
            if cat == "network":
                with tracer.start_as_current_span("tool service_status") as s2:
                    s2.set_attribute("tool.name", "service_status")
                    status = (HERE / "data" / "service_status.json").read_text()
            escalated = cat == "security" or prio == "P1"
            if escalated:
                with tracer.start_as_current_span("tool create_incident") as s3:
                    s3.set_attribute("tool.name", "create_incident")
                    s3.set_attribute("incident.priority", prio)
            ctx = f"KB:\n{article}\nService status: {status}"
            if c["max_context_chars"]:
                ctx = ctx[: c["max_context_chars"]]
            ans = llm_call("answer", [{"role": "system", "content": "You are the IT service desk assistant. Answer using the KB. "
                                       + ("Tell the user a human analyst has been assigned. " if escalated else "")},
                                      {"role": "user", "content": f"{ctx}\n\nTicket: {ticket['text']}"}], model, ticket_id=ticket["ticket_id"])
            span.set_attribute("ticket.escalated", escalated)
            span.set_attribute("ticket.outcome", "escalated" if escalated else "answered")
            log.info(json.dumps({"ticket": ticket["ticket_id"], "category": cat, "priority": prio, "escalated": escalated}))
            return {"ticket_id": ticket["ticket_id"], "category": cat, "priority": prio, "escalated": escalated, "answer": ans.text}
        except Exception as e:  # noqa: BLE001  (record, mark the trace as failed, and let the caller decide)
            span.record_exception(e)
            span.set_status(Status(StatusCode.ERROR, str(e)))
            span.set_attribute("ticket.outcome", "failed")
            log.error(json.dumps({"ticket": ticket["ticket_id"], "error": str(e)}))
            return {"ticket_id": ticket["ticket_id"], "error": str(e)}


# ---------------------------------------------------------------- offline mock with realistic timing
RULES = [("security", r"phish|suspicious|stolen|strange mfa|clicked a link"), ("access", r"password|locked|access to|mfa"),
         ("network", r"vpn|internet|wi-fi|reach the erp"), ("hardware", r"screen|printer|docking|boot"), ("software", r".")]


def _mock(messages, tools, json_mode):
    sys_msg = messages[0]["content"] if messages else ""
    if "Classify" not in sys_msg and "IT service desk assistant" not in sys_msg:
        return None
    u = messages[-1]["content"]
    h = _hash(u)
    if "Classify" in sys_msg:
        time.sleep(0.01 + (h % 20) / 1000)
        t = u.lower()
        cat = next(c for c, p in RULES if re.search(p, t))
        prio = "P1" if re.search(r"phish|clicked|stolen|whole .* site", t) else "P2" if re.search(r"no internet|does not boot|strange mfa", t) else \
            "P4" if re.search(r"need|printer|screen|slow|docking", t) else "P3"
        if fault() == "model_drift" and "triage bot" in sys_msg and h % 3 == 0:
            cat = {"security": "access", "network": "hardware", "access": "software"}.get(cat, cat)      # the v2 prompt lost the definitions
            prio = "P3"
        return llm.LLMResponse(json.dumps({"category": cat, "priority": prio}), [], {"input_tokens": len(sys_msg + u) // 4, "output_tokens": 15}, "mock")
    time.sleep(0.02 + (h % 40) / 1000)
    first = re.search(r"KB:\n# \S+ [^\n]+\n([^\n]+)", u)
    return llm.LLMResponse(f"Thanks for your ticket. {first.group(1) if first else ''}", [], {"input_tokens": len(sys_msg + u) // 4, "output_tokens": 60}, "mock")


if llm.PROVIDER == "mock":
    llm.MOCK_HANDLERS.append(_mock)

if __name__ == "__main__":
    t = {"ticket_id": "INC-DEMO", "text": " ".join(sys.argv[1:]) or "VPN keeps disconnecting every 5 minutes"}
    out = handle(t)
    telemetry.flush()
    print(json.dumps(out, indent=2))
    print("\nSpans appended to output/spans.jsonl · logs in output/agent.log · see: python trace_explorer.py --last")
