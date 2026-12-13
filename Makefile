.PHONY: lint format install chat

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run ty check

format:
	uv run ruff check --fix .
	uv run ruff format .

install:
	uv sync

chat:
	uv run --env-file .env python -m harness.harness
