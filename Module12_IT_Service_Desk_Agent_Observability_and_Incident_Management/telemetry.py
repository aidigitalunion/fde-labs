"""OpenTelemetry setup: traces to a local JSONL file (always) and to an OTLP collector (optional).

Optional live UI (any OTLP backend, all open source):
  docker run -d -p 16686:16686 -p 4318:4318 jaegertracing/all-in-one:latest      # Jaeger UI  http://localhost:16686
  docker run -d -p 6006:6006 -p 4317:4317 arizephoenix/phoenix:latest            # Phoenix UI http://localhost:6006 (LLM-aware)
  pip install opentelemetry-exporter-otlp
  set OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318   (PowerShell: $env:OTEL_EXPORTER_OTLP_ENDPOINT="http://localhost:4318")
"""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanExporter, SpanExportResult

OUT = Path(__file__).parent / "output"


class JsonlSpanExporter(SpanExporter):
    """Writes one JSON object per finished span. Easy to read with pandas, jq or the scripts in this lab."""

    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(exist_ok=True)

    def export(self, spans):
        with open(self.path, "a", encoding="utf-8") as f:
            for s in spans:
                f.write(json.dumps({
                    "name": s.name, "trace_id": format(s.context.trace_id, "032x"), "span_id": format(s.context.span_id, "016x"),
                    "parent_id": format(s.parent.span_id, "016x") if s.parent else None,
                    "start": s.start_time, "duration_ms": round((s.end_time - s.start_time) / 1e6, 2),
                    "status": s.status.status_code.name, "attributes": dict(s.attributes or {}),
                    "events": [{"name": e.name, **dict(e.attributes or {})} for e in s.events],
                }, default=str) + "\n")
        return SpanExportResult.SUCCESS

    def shutdown(self):
        pass


_provider = None


def setup(service_name: str = "service-desk-agent") -> trace.Tracer:
    global _provider
    if _provider is None:
        _provider = TracerProvider(resource=Resource.create({"service.name": service_name, "service.version": "2.3.0", "deployment.environment": "lab"}))
        _provider.add_span_processor(SimpleSpanProcessor(JsonlSpanExporter(OUT / "spans.jsonl")))
        if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
            try:
                from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
                from opentelemetry.sdk.trace.export import BatchSpanProcessor
                _provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"].rstrip("/") + "/v1/traces")))
            except ImportError:
                print("OTEL_EXPORTER_OTLP_ENDPOINT set but opentelemetry-exporter-otlp not installed: pip install opentelemetry-exporter-otlp")
        trace.set_tracer_provider(_provider)
    return trace.get_tracer("service-desk-agent")


def flush():
    if _provider:
        _provider.force_flush()


class TraceContextFilter(logging.Filter):
    """Adds the current trace_id to every log line, so logs and traces can be joined."""

    def filter(self, record):
        ctx = trace.get_current_span().get_span_context()
        record.trace_id = format(ctx.trace_id, "032x") if ctx.is_valid else "-"
        return True


def get_logger() -> logging.Logger:
    log = logging.getLogger("agent")
    if not log.handlers:
        OUT.mkdir(exist_ok=True)
        h = logging.FileHandler(OUT / "agent.log", encoding="utf-8")
        h.setFormatter(logging.Formatter('{"ts":"%(asctime)s","level":"%(levelname)s","trace_id":"%(trace_id)s","msg":%(message)s}'))
        h.addFilter(TraceContextFilter())
        log.addHandler(h)
        log.setLevel(logging.INFO)
    return log
