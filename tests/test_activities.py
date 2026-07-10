import pytest
from temporalio.testing import ActivityEnvironment
from temporalio.exceptions import ApplicationError

from agent_runtime.activities.activities import generate_code, execute_in_sandbox


async def test_generate_code_activity():
    env = ActivityEnvironment()
    code = await env.run(generate_code, "add 1 and 2", "run-x")
    assert "print" in code


async def test_execute_in_sandbox_rejects_empty_code():
    env = ActivityEnvironment()
    with pytest.raises(ApplicationError):
        await env.run(execute_in_sandbox, "", "run-y")


@pytest.mark.integration
async def test_execute_in_sandbox_runs_code():
    env = ActivityEnvironment()
    out = await env.run(execute_in_sandbox, "print(6*7)", "run-z")
    assert out["exit_code"] == 0
    assert out["stdout"].strip() == "42"
