import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Span:
    trace_id: str
    span_id: str
    name: str
    start: str
    end: str | None = None
    input: dict = field(default_factory=dict)
    output: dict | None = None
    metadata: dict = field(default_factory=dict)
    status: str = "ok"
    latency_ms: float | None = None


class Trace:
    def __init__(self, trace_id, name, exporter, input=None, metadata=None):
        self._exporter = exporter
        self._start_dt = datetime.now(timezone.utc)
        self.span = Span(
            trace_id=trace_id,
            span_id=uuid.uuid4().hex[:16],
            name=name,
            start=self._start_dt.isoformat(),
            input=input or {},
            metadata=metadata or {},
        )

    def __enter__(self):
        return self

    def set_output(self, output):
        self.span.output = output

    def set_error(self, message):
        self.span.status = "error"
        self.span.metadata["error"] = message

    def __exit__(self, exc_type, exc, tb):
        end_dt = datetime.now(timezone.utc)
        self.span.end = end_dt.isoformat()
        self.span.latency_ms = (end_dt - self._start_dt).total_seconds() * 1000
        if exc is not None:
            self.span.status = "error"
            self.span.metadata["error"] = f"{exc_type.__name__}: {exc}"
        self._exporter.export(self.span)
        return False
