import asyncio

import httpx
from temporalio import activity
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

from agent_runtime.api.app import app, get_client
from agent_runtime.config import settings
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


async def test_api_start_and_status():
    async with await WorkflowEnvironment.start_time_skipping() as env:
        async def _override():
            return env.client

        app.dependency_overrides[get_client] = _override

        async with Worker(
            env.client,
            task_queue=settings.task_queue,
            workflows=[AgentRunWorkflow],
            activities=[generate_code, fake_execute],
        ):
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
                r = await ac.post("/runs", json={"task": "add 2 and 3"})
                assert r.status_code == 200
                run_id = r.json()["run_id"]

                final = None
                for _ in range(50):
                    s = await ac.get(f"/runs/{run_id}")
                    final = s.json()
                    if final["state"] in ("completed", "failed"):
                        break
                    await asyncio.sleep(0.1)

                assert final["state"] == "completed"
                assert final["result"]["stdout"].strip() == "5"
