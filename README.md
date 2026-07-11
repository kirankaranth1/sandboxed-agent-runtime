# Sandboxed multi-agent runtime

Runs a two-agent system as a durable Temporal workflow. One agent turns a task into a Python snippet; 2nd agent runs that snippet inside a locked-down, no-network container. 
The workflow is durable, so a run survives a worker crash and resumes without repeating the work it already finished. The generated code is untrusted, which is the whole reason the sandbox exists. 

This is the shape of a real agent harness: an LLM writes code, and something has to run it safely.

The code-gen agent is a deterministic stub, not a live LLM call. It sits behind a one-method interface, so a real model is a one-line swap. I stubbed it on purpose to keep runs reproducible and free while building the parts that actually matter here, durability and safe execution.

## Architecture

- **API** (FastAPI): thin Temporal client, holds no run state.
- **Worker**: hosts the workflow and its two activities. This is where durability lives.
- **Temporal**: local dev server, or docker-compose with Postgres.
- **Sandbox**: one fresh, hardened `docker run` per execution.

```
POST /runs -> AgentRunWorkflow
                -> generate_code       (agent writes code)
                -> execute_in_sandbox  (docker run --network none --read-only ...)
           -> GET /runs/{id}/stream    (SSE status until done)
```

The workflow is deterministic orchestration only. Everything with a side effect (launching a container, writing a trace) is an activity, so Temporal can replay the workflow after a crash and reuse recorded activity results instead of redoing them.

## Run it

Needs Docker running, Python 3.10, and the Temporal CLI (`brew install temporal`).

```
make install        # venv + deps
make sandbox-build  # build the sandbox image
make dev            # terminal 1: temporal server (UI on :8233)
make worker         # terminal 2: worker
make api            # terminal 3: API on :8000
```

```
curl -XPOST localhost:8000/runs -H 'content-type: application/json' -d '{"task":"add 2 and 3"}'
curl -N localhost:8000/runs/<run_id>/stream
```

`make test` runs the suite. One of the tests replays a crashed run and proves the code-gen step is recorded once and never repeated. The demo video shows the same thing end to end: kill the worker mid-run with `kill -9`, restart it, and watch Temporal finish the run.

## Isolation model

The untrusted code runs as a `docker run` with a strict flag set. Each flag closes one door.

| Flag | Effect |
|---|---|
| `--network none` | no network, host or internet |
| `--read-only`, `--tmpfs /tmp:noexec` | no persistence, and no writing then running a file |
| `--cap-drop ALL` | no Linux capabilities |
| `--security-opt no-new-privileges` | no setuid escalation |
| `--user 65534` | runs as nobody, never root |
| `--pids-limit`, `--memory`, `--cpus` | no fork bombs, OOM, or CPU abuse |
| `--rm`, no mounts | ephemeral; code is piped in over stdin, never written to disk |

On top of the flags, the activity enforces a wall-clock timeout and kills the container if it overruns. `tests/test_sandbox_isolation.py` runs real containers and asserts the network is blocked, the process is non-root, the root filesystem is read-only, and a runaway loop gets killed.

Docker's default seccomp profile stays on; it already blocks around 44 dangerous syscalls. I didn't hand-roll a tighter allowlist because a too-tight profile is brittle across host kernels and would make this flaky to run on your machine. In production I'd generate a minimal per-workload profile from real syscall traces and pin it.

## Retry and timeouts

- Retryable is the default. A transient failure that raises (a Docker spawn blip) retries with exponential backoff, 3 attempts.
- Bad input fails fast. Empty code raises a non-retryable error, since retrying it can't help.
- Every activity has a `start_to_close` timeout, and the sandbox step is hard-bounded at the container level as well.
- The sandbox activity heartbeats every second while the container runs. If the worker dies mid-execution, Temporal detects it through the heartbeat timeout and re-dispatches the activity to a live worker.

That heartbeat is what makes resume work. A killed worker doesn't strand a run, and the code-gen step that already finished is replayed from history rather than recomputed.

## Multi-tenant production hardening

This is not fully built into this demo. The shape I'd ship:

- `tenant_id` threaded end to end: API header, workflow memo, activity, trace metadata, container label.
- Per-tenant task queues or namespaces for quotas and noisy-neighbor isolation.
- A separate sandbox executor pool, never the worker host. Untrusted code doesn't share a box with the orchestrator.
- Default-deny egress. No secrets or credentials reach the sandbox, ever.
- Per-tenant rate, concurrency, and cost limits.
- Tenant-scoped, encrypted traces with a retention policy.
- A pinned, minimal, scanned base image, plus audit logs and alerts on policy violations, OOM, and timeouts.

## Local vs production isolation

I built this on a Mac, so the sandbox is a hardened container. A container shares the host kernel, so a kernel bug is a full escape; seccomp and dropped capabilities shrink that surface but don't remove it. In production I'd run the sandbox on a Linux executor pool behind gVisor or Firecracker, with the container flags here as the inner layer, and pick the layer by threat: container for low-risk, gVisor for medium, Firecracker for hostile.
