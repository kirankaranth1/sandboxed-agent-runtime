from agent_runtime.agents.llm import LLMClient


class CodegenAgent:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    def generate(self, task: str) -> str:
        prompt = f"Write a Python program for this task:\n{task}"
        return self.llm.complete(prompt)
