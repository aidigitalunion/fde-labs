"""Kempen Pharma SOP Assistant — a small, production-shaped FastAPI service for the deployment pipeline lab.

Endpoints
  GET  /health    liveness: the process is up
  GET  /ready     readiness: SOPs indexed and LLM configured (Kubernetes only sends traffic when ready)
  GET  /version   build information (version, git sha, model) — part of the release record
  POST /ask       {"question": "..."} → answer with SOP citations, or a refusal
  GET  /metrics   Prometheus text format: requests, refusals, errors, latency histogram

Configuration comes ONLY from environment variables (12-factor): LLM_PROVIDER, LLM_BASE_URL, LLM_MODEL, LLM_API_KEY,
APP_VERSION, GIT_SHA, SOP_DIR, MIN_SCORE, MAX_QUESTION_CHARS, LOG_LEVEL.

Run locally:  uvicorn app.main:app --reload --port 8000
"""
from __future__ import annotations

import json
import logging
import math
import os
import re
import sys
import time
import uuid
from collections import Counter
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from app import llm

APP_VERSION = os.getenv("APP_VERSION", "0.0.0-dev")
GIT_SHA = os.getenv("GIT_SHA", "local")
SOP_DIR = Path(os.getenv("SOP_DIR", Path(__file__).resolve().parents[1] / "data" / "sops"))
MIN_SCORE = float(os.getenv("MIN_SCORE", "1.5"))
MAX_Q = int(os.getenv("MAX_QUESTION_CHARS", "500"))

logging.basicConfig(stream=sys.stdout, level=os.getenv("LOG_LEVEL", "INFO"), format="%(message)s")
log = logging.getLogger("sop-assistant")
STOP = set("a an the is are of to in for on and or by be what how who when which within after before must do does can i we our".split())
SYSTEM = ("You are the SOP assistant of Kempen Pharma. Answer ONLY from the SOP excerpts provided. "
          "Cite every statement as [SOP-ID §Section]. If the excerpts do not answer the question, say you cannot find it in the SOPs. "
          "You support, not replace, the quality system: for GMP decisions refer to QA.")


def tok(t: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in STOP and len(w) > 1]


class Index:
    def __init__(self, folder: Path):
        self.chunks = []
        for p in sorted(folder.glob("*.md")):
            text = p.read_text(encoding="utf-8")
            sid = re.search(r"sop_id:\s*(\S+)", text).group(1)
            for sec in re.split(r"\n## ", text)[1:]:
                head, _, body = sec.partition("\n")
                self.chunks.append({"sop_id": sid, "section": head.strip(), "text": body.strip(), "toks": tok(head + " " + body)})
        n = len(self.chunks)
        df = Counter(w for c in self.chunks for w in set(c["toks"]))
        self.idf = {w: math.log(1 + (n - d + .5) / (d + .5)) for w, d in df.items()}
        self.avg = sum(len(c["toks"]) for c in self.chunks) / max(n, 1)

    def search(self, q: str, k: int = 3) -> list[tuple[float, dict]]:
        qt = tok(q)
        scored = []
        for c in self.chunks:
            tf = Counter(c["toks"])
            s = sum(self.idf.get(w, 0) * tf[w] * 2.2 / (tf[w] + 1.2 * (.25 + .75 * len(c["toks"]) / self.avg)) for w in qt)
            scored.append((round(s, 3), c))
        return sorted(scored, key=lambda x: -x[0])[:k]


INDEX = Index(SOP_DIR)
METRICS = {"requests_total": 0, "refusals_total": 0, "errors_total": 0}
BUCKETS = [100, 250, 500, 1000, 2500, 5000, 10000, 30000]
HIST = {b: 0 for b in BUCKETS}
LAT_SUM = [0.0]
COMPLETED = [0]

app = FastAPI(title="Kempen Pharma SOP Assistant", version=APP_VERSION)


class AskIn(BaseModel):
    question: str = Field(min_length=3)


class Citation(BaseModel):
    sop_id: str
    section: str
    score: float


class AskOut(BaseModel):
    request_id: str
    answer: str
    citations: list[Citation]
    refused: bool
    model: str
    latency_ms: float
    version: str


@app.middleware("http")
async def access_log(request: Request, call_next):
    t0 = time.perf_counter()
    resp = await call_next(request)
    log.info(json.dumps({"event": "http", "path": request.url.path, "status": resp.status_code, "ms": round((time.perf_counter() - t0) * 1000, 1), "version": APP_VERSION}))
    return resp


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    if not INDEX.chunks:
        raise HTTPException(503, "no SOPs indexed")
    return {"status": "ready", "chunks": len(INDEX.chunks), "llm": llm.describe()}


@app.get("/version")
def version():
    return {"version": APP_VERSION, "git_sha": GIT_SHA, "llm_provider": llm.PROVIDER, "llm_model": llm.MODEL, "sops": sorted({c["sop_id"] for c in INDEX.chunks})}


@app.post("/ask", response_model=AskOut)
def ask(body: AskIn):
    t0 = time.perf_counter()
    rid = uuid.uuid4().hex[:12]
    METRICS["requests_total"] += 1
    if len(body.question) > MAX_Q:
        raise HTTPException(413, f"question longer than {MAX_Q} characters")
    hits = [(s, c) for s, c in INDEX.search(body.question) if s >= MIN_SCORE]
    if not hits:
        METRICS["refusals_total"] += 1
        answer, refused = "I cannot find this in the effective SOPs. Please contact QA.", True
    else:
        ctx = "\n\n".join(f"[{c['sop_id']} §{c['section']}] {c['text']}" for _, c in hits)
        try:
            answer = llm.chat([{"role": "system", "content": SYSTEM}, {"role": "user", "content": f"SOP excerpts:\n{ctx}\n\nQuestion: {body.question}"}]).text.strip()
        except Exception as e:  # noqa: BLE001
            METRICS["errors_total"] += 1
            log.error(json.dumps({"event": "llm_error", "request_id": rid, "error": str(e)[:200]}))
            raise HTTPException(502, "language model unavailable") from e
        refused = False
    ms = round((time.perf_counter() - t0) * 1000, 1)
    for b in BUCKETS:
        if ms <= b:
            HIST[b] += 1
    LAT_SUM[0] += ms
    COMPLETED[0] += 1
    log.info(json.dumps({"event": "ask", "request_id": rid, "refused": refused, "citations": [c["sop_id"] for _, c in hits], "ms": ms}))
    return AskOut(request_id=rid, answer=answer, citations=[Citation(sop_id=c["sop_id"], section=c["section"], score=s) for s, c in hits],
                  refused=refused, model=llm.MODEL, latency_ms=ms, version=APP_VERSION)


@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    lines = []
    for k, v in METRICS.items():
        lines += [f"# TYPE sop_assistant_{k} counter", f"sop_assistant_{k} {v}"]
    lines.append("# TYPE sop_assistant_latency_ms histogram")
    lines += [f'sop_assistant_latency_ms_bucket{{le="{b}"}} {HIST[b]}' for b in BUCKETS]
    lines += [f'sop_assistant_latency_ms_bucket{{le="+Inf"}} {COMPLETED[0]}', f"sop_assistant_latency_ms_sum {LAT_SUM[0]}",
              f"sop_assistant_latency_ms_count {COMPLETED[0]}"]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- offline mock (LLM_PROVIDER=mock): answers with the top excerpt + citation
def _mock(messages, tools, json_mode):
    """Picks the excerpt sentence that best overlaps the question and cites it (stands in for a real model)."""
    if not messages or "Kempen Pharma" not in messages[0]["content"]:
        return None
    u = messages[-1]["content"]
    def stem(t):
        return {w[:5] for w in tok(t)}

    q = stem(u.rsplit("Question:", 1)[1])
    best = max(((len(q & stem(sent)), sent, m.group(1), m.group(2)) for m in re.finditer(r"\[(SOP-[\w-]+) §([^\]]+)\] ([^\n]+)", u)
                for sent in re.split(r"(?<=\.) ", m.group(3))), key=lambda x: x[0])
    return llm.LLMResponse(f"{best[1]} [{best[2]} §{best[3]}]", [], {"input_tokens": len(u) // 4, "output_tokens": 40}, "mock")


if llm.PROVIDER == "mock":
    llm.MOCK_HANDLERS.append(_mock)
