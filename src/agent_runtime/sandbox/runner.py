import subprocess
import time
import uuid
from dataclasses import dataclass

from agent_runtime.config import settings


@dataclass
class SandboxResult:
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool
    duration_ms: float


def _build_command(name: str, image: str) -> list[str]:
    return [
        "docker", "run", "--rm", "-i",
        "--name", name,
        "--network", "none",
        "--read-only",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--pids-limit", str(settings.sandbox_pids),
        "--memory", settings.sandbox_memory,
        "--memory-swap", settings.sandbox_memory,
        "--cpus", settings.sandbox_cpus,
        "--user", "65534:65534",
        image,
    ]


def run_untrusted(code, *, timeout_s=None, image=None) -> SandboxResult:
    timeout_s = timeout_s or settings.sandbox_timeout_s
    image = image or settings.sandbox_image
    name = f"sandbox-{uuid.uuid4().hex[:12]}"
    cmd = _build_command(name, image)
    start = time.monotonic()
    try:
        proc = subprocess.run(
            cmd, input=code, capture_output=True, text=True, timeout=timeout_s
        )
        return SandboxResult(
            exit_code=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
            timed_out=False,
            duration_ms=(time.monotonic() - start) * 1000,
        )
    except subprocess.TimeoutExpired as exc:
        subprocess.run(["docker", "kill", name], capture_output=True)
        out = exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        err = exc.stderr.decode() if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return SandboxResult(
            exit_code=-1,
            stdout=out,
            stderr=err,
            timed_out=True,
            duration_ms=(time.monotonic() - start) * 1000,
        )
