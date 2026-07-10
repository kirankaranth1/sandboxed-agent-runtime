import asyncio

from temporalio.client import Client
from temporalio.worker import Worker

from agent_runtime.config import settings
from agent_runtime.workflows.run_workflow import AgentRunWorkflow
from agent_runtime.activities.activities import generate_code, execute_in_sandbox


async def main() -> None:
    client = await Client.connect(settings.temporal_target)
    worker = Worker(
        client,
        task_queue=settings.task_queue,
        workflows=[AgentRunWorkflow],
        activities=[generate_code, execute_in_sandbox],
    )
    print(f"worker started on task queue '{settings.task_queue}'")
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
