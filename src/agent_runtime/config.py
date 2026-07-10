from pydantic import BaseModel


class Settings(BaseModel):
    task_queue: str = "agent-runtime"
    temporal_target: str = "localhost:7233"
    sandbox_image: str = "agent-sandbox:latest"
    sandbox_timeout_s: int = 30
    sandbox_memory: str = "256m"
    sandbox_pids: int = 128
    sandbox_cpus: str = "1"
    trace_dir: str = "./traces"


settings = Settings()
