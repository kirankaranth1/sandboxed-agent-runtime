import pytest

from agent_runtime.agents.llm import StubLLM
from agent_runtime.agents.codegen import CodegenAgent
from agent_runtime.agents.execution import ExecutionAgent


def test_codegen_returns_runnable_code():
    code = CodegenAgent(StubLLM()).generate("add 2 and 3")
    assert "print" in code


def test_stub_uses_task_numbers():
    code = CodegenAgent(StubLLM()).generate("add 2 and 3")
    assert "2" in code and "3" in code


@pytest.mark.integration
def test_execution_agent_runs_generated_code():
    code = CodegenAgent(StubLLM()).generate("add 2 and 3")
    result = ExecutionAgent().run(code)
    assert result.exit_code == 0
    assert result.stdout.strip() == "5"
