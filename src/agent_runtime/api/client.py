from temporalio.client import Client

from agent_runtime.config import settings


async def get_temporal_client() -> Client:
    return await Client.connect(settings.temporal_target)
