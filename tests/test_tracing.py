import json

from agent_runtime.tracing.span import Trace
from agent_runtime.tracing.exporter import FileExporter


def test_span_written_with_latency(tmp_path):
    exp = FileExporter(str(tmp_path))
    with Trace("run-1", "generate_code", exp, input={"task": "add"}) as s:
        s.set_output({"code": "print(1)"})
    rec = json.loads((tmp_path / "run-1.jsonl").read_text().strip())
    assert rec["trace_id"] == "run-1"
    assert rec["name"] == "generate_code"
    assert rec["status"] == "ok"
    assert rec["output"] == {"code": "print(1)"}
    assert rec["latency_ms"] >= 0


def test_span_error(tmp_path):
    exp = FileExporter(str(tmp_path))
    try:
        with Trace("run-2", "exec", exp):
            raise ValueError("boom")
    except ValueError:
        pass
    rec = json.loads((tmp_path / "run-2.jsonl").read_text().strip())
    assert rec["status"] == "error"
    assert "boom" in rec["metadata"]["error"]


def test_two_spans_same_trace_appended(tmp_path):
    exp = FileExporter(str(tmp_path))
    with Trace("run-3", "step-a", exp):
        pass
    with Trace("run-3", "step-b", exp):
        pass
    lines = (tmp_path / "run-3.jsonl").read_text().strip().splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["name"] == "step-a"
    assert json.loads(lines[1])["name"] == "step-b"
