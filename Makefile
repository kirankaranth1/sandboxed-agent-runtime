.PHONY: install sandbox-build dev worker api test

install:
	python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"

sandbox-build:
	docker build -t agent-sandbox:latest docker/sandbox

dev:
	temporal server start-dev --db-filename temporal.db

worker:
	.venv/bin/python -m agent_runtime.worker

api:
	.venv/bin/uvicorn agent_runtime.api.app:app --port 8000

test:
	.venv/bin/pytest -v
