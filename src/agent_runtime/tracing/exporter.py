import json
import os
from dataclasses import asdict
from pathlib import Path
from typing import Protocol

from agent_runtime.tracing.span import Span


class SpanExporter(Protocol):
    def export(self, span: Span) -> None: ...


class FileExporter:
    def __init__(self, directory: str):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def export(self, span: Span) -> None:
        path = self.directory / f"{span.trace_id}.jsonl"
        with path.open("a") as f:
            f.write(json.dumps(asdict(span)) + "\n")


class ConsoleExporter:
    def export(self, span: Span) -> None:
        print(json.dumps(asdict(span)))


def get_exporter() -> SpanExporter:
    if os.getenv("TRACE_SINK", "file") == "console":
        return ConsoleExporter()
    from agent_runtime.config import settings

    return FileExporter(settings.trace_dir)
