from agent_runtime.sandbox.runner import SandboxResult, run_untrusted


class ExecutionAgent:
    def run(self, code: str, timeout_s: int | None = None) -> SandboxResult:
        return run_untrusted(code, timeout_s=timeout_s)
