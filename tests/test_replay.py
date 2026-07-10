from temporalio import activity
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker, Replayer

from agent_runtime.workflows.run_workflow import AgentRunWorkflow
from agent_runtime.activities.activities import generate_code


@activity.defn(name="execute_in_sandbox")
async def fake_execute(code, run_id):
    return {
        "exit_code": 0,
        "stdout": "5\n",
        "stderr": "",
        "timed_out": False,
        "duration_ms": 1.0,
    }


async def test_workflow_history_replays_deterministically():
    async with await WorkflowEnvironment.start_time_skipping() as env:
        async with Worker(
            env.client,
            task_queue="tq",
            workflows=[AgentRunWorkflow],
            activities=[generate_code, fake_execute],
        ):
            handle = await env.client.start_workflow(
                AgentRunWorkflow.run,
                args=["add 2 and 3", "run-r"],
                id="wf-replay",
                task_queue="tq",
            )
            await handle.result()
            history = await handle.fetch_history()

    await Replayer(workflows=[AgentRunWorkflow]).replay_workflow(history)
