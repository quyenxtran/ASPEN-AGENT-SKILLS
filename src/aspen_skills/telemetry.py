from __future__ import annotations

import json
import os
from pathlib import Path
from threading import Lock

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    SimpleSpanProcessor,
    SpanExportResult,
    SpanExporter,
)

from aspen_skills.config import Settings


_TRACING_READY = False
_TRACING_LOCK = Lock()


class JsonlSpanExporter(SpanExporter):
    def __init__(self, output_path: Path):
        self.output_path = output_path
        self.output_path.parent.mkdir(parents=True, exist_ok=True)

    def export(self, spans: list[ReadableSpan]) -> SpanExportResult:
        output_path = Path(os.getenv("ASPEN_SKILLS_TRACE_PATH", str(self.output_path)))
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("a", encoding="utf-8") as handle:
            for span in spans:
                record = {
                    "name": span.name,
                    "trace_id": f"{span.context.trace_id:032x}",
                    "span_id": f"{span.context.span_id:016x}",
                    "parent_span_id": (
                        f"{span.parent.span_id:016x}" if span.parent is not None else None
                    ),
                    "start_time_unix_nano": span.start_time,
                    "end_time_unix_nano": span.end_time,
                    "attributes": dict(span.attributes),
                    "status_code": span.status.status_code.name,
                }
                handle.write(json.dumps(record) + "\n")
        return SpanExportResult.SUCCESS

    def shutdown(self) -> None:
        return None


def _normalize_otlp_endpoint(raw_endpoint: str) -> str:
    endpoint = raw_endpoint.rstrip("/")
    if endpoint.endswith("/v1/traces"):
        return endpoint
    return endpoint + "/v1/traces"


def configure_tracing(settings: Settings):
    global _TRACING_READY

    with _TRACING_LOCK:
        if not _TRACING_READY:
            resource = Resource.create({"service.name": "aspen-skills-process-index"})
            provider = TracerProvider(resource=resource)
            provider.add_span_processor(SimpleSpanProcessor(JsonlSpanExporter(settings.trace_path)))

            otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT", "").strip()
            if otlp_endpoint:
                provider.add_span_processor(
                    BatchSpanProcessor(OTLPSpanExporter(endpoint=_normalize_otlp_endpoint(otlp_endpoint)))
                )

            trace.set_tracer_provider(provider)
            _TRACING_READY = True

    return trace.get_tracer("aspen_skills.process_index")
