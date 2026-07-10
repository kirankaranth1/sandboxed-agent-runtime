import asyncio

from temporalio import activity
from temporalio.exceptions import ApplicationError

from agent_runtime.agents.codegen import CodegenAgent
from agent_runtime.agents.execution import ExecutionAgent
from agent_runtime.agents.llm import StubLLM
from agent_runtime.sandbox.runner import run_untrusted
from agent_runtime.tracing import Trace, get_exporter


@activity.defn
async def generate_code(task: str, run_id: str) -> str:
    with Trace(run_id, "generate_code", get_exporter(), input={"task": task}) as span:
        code = CodegenAgent(StubLLM()).generate(task)
        span.set_output({"code": code})
    return code


@activity.defn
async def execute_in_sandbox(code: str, run_id: str) -> dict:
    if not code.strip():
        raise ApplicationError("empty code submitted", non_retryable=True)

    with Trace(run_id, "execute_in_sandbox", get_exporter(), input={"code": code}) as span:
        task = asyncio.create_task(asyncio.to_thread(run_untrusted, code))
        while not task.done():
            activity.heartbeat("sandbox running")
            await asyncio.sleep(1)
        result = await task
        output = {
            "exit_code": result.exit_code,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "timed_out": result.timed_out,
            "duration_ms": result.duration_ms,
        }
        span.set_output(output)
    return output
