import re
from typing import Protocol


class LLMClient(Protocol):
    def complete(self, prompt: str) -> str: ...


class StubLLM:
    def complete(self, prompt: str) -> str:
        if "sleep" in prompt.lower():
            return "import time\ntime.sleep(6)\nprint('done after sleep')"
        numbers = re.findall(r"-?\d+", prompt)
        if numbers:
            return f"print(sum([{', '.join(numbers)}]))"
        return "print('hello from the sandbox')"
