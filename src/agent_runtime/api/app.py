import asyncio
import json
import uuid
from dataclasses import asdict

from fastapi import Depends, FastAPI, Header
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse
from temporalio.client import Client

from agent_runtime.api.client import get_temporal_client
from agent_runtime.config import settings
from agent_runtime.workflows.run_workflow import AgentRunWorkflow

app = FastAPI(title="Sandboxed Agent Runtime")

_TERMINAL = {"completed", "failed"}


class RunRequest(BaseModel):
    task: str


async def get_client() -> Client:
    return await get_temporal_client()


@app.post("/runs")
async def start_run(
    req: RunRequest,
    x_tenant_id: str = Header(default="default"),
    client: Client = Depends(get_client),
):
    run_id = f"run-{uuid.uuid4().hex[:12]}"
    await client.start_workflow(
        AgentRunWorkflow.run,
        args=[req.task, run_id],
        id=run_id,
        task_queue=settings.task_queue,
        memo={"tenant_id": x_tenant_id},
    )
    return {"run_id": run_id}


@app.get("/runs/{run_id}")
async def get_run(run_id: str, client: Client = Depends(get_client)):
    handle = client.get_workflow_handle(run_id)
    status = await handle.query(AgentRunWorkflow.get_status)
    return asdict(status)


@app.get("/runs/{run_id}/stream")
async def stream_run(run_id: str, client: Client = Depends(get_client)):
    handle = client.get_workflow_handle(run_id)

    async def event_gen():
        while True:
            status = await handle.query(AgentRunWorkflow.get_status)
            yield {"data": json.dumps(asdict(status))}
            if status.state in _TERMINAL:
                break
            await asyncio.sleep(0.5)

    return EventSourceResponse(event_gen())
