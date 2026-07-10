from dataclasses import dataclass
from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from agent_runtime.activities.activities import generate_code, execute_in_sandbox


@dataclass
class StepStatus:
    name: str
    state: str = "pending"
    detail: str = ""


@dataclass
class RunStatus:
    run_id: str
    state: str
    steps: list[StepStatus]
    result: dict | None = None


@workflow.defn
class AgentRunWorkflow:
    def __init__(self) -> None:
        self._status = RunStatus(
            run_id="",
            state="pending",
            steps=[StepStatus("generate_code"), StepStatus("execute_in_sandbox")],
        )

    @workflow.run
    async def run(self, task: str, run_id: str) -> RunStatus:
        self._status.run_id = run_id
        self._status.state = "running"

        retry = RetryPolicy(
            initial_interval=timedelta(seconds=1),
            backoff_coefficient=2.0,
            maximum_attempts=3,
        )

        try:
            self._set_step("generate_code", "running")
            code = await workflow.execute_activity(
                generate_code,
                args=[task, run_id],
                start_to_close_timeout=timedelta(seconds=30),
                retry_policy=retry,
            )
            self._set_step("generate_code", "completed")

            self._set_step("execute_in_sandbox", "running")
            result = await workflow.execute_activity(
                execute_in_sandbox,
                args=[code, run_id],
                start_to_close_timeout=timedelta(seconds=60),
                heartbeat_timeout=timedelta(seconds=5),
                retry_policy=retry,
            )
            self._set_step("execute_in_sandbox", "completed")

            self._status.result = result
            self._status.state = "completed"
            return self._status
        except Exception:
            for step in self._status.steps:
                if step.state == "running":
                    step.state = "failed"
            self._status.state = "failed"
            raise

    @workflow.query
    def get_status(self) -> RunStatus:
        return self._status

    def _set_step(self, name: str, state: str, detail: str = "") -> None:
        for step in self._status.steps:
            if step.name == name:
                step.state = state
                step.detail = detail
