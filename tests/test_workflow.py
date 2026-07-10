from temporalio import activity
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

from agent_runtime.workflows.run_workflow import AgentRunWorkflow
from agent_runtime.activities.activities import generate_code


@activity.defn(name="execute_in_sandbox")
async def fake_execute(code: str, run_id: str) -> dict:
    return {
        "exit_code": 0,
        "stdout": "5\n",
        "stderr": "",
        "timed_out": False,
        "duration_ms": 1.0,
    }


async def test_workflow_end_to_end():
    async with await WorkflowEnvironment.start_time_skipping() as env:
        async with Worker(
            env.client,
            task_queue="tq",
            workflows=[AgentRunWorkflow],
            activities=[generate_code, fake_execute],
        ):
            result = await env.client.execute_workflow(
                AgentRunWorkflow.run,
                args=["add 2 and 3", "run-1"],
                id="wf-1",
                task_queue="tq",
            )
            assert result.state == "completed"
            assert result.result["stdout"].strip() == "5"
            assert [s.state for s in result.steps] == ["completed", "completed"]
