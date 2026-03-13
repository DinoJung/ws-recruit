.PHONY: up down test-backend test-frontend lint typecheck migrate

up:
	docker compose up -d

down:
	docker compose down

test-backend:
	cd backend && uv run pytest --tb=short -q

test-frontend:
	cd frontend && npm test run

lint:
	cd backend && uv run ruff check .
	cd frontend && npm run lint

typecheck:
	cd backend && uv run mypy app/ --strict
	cd frontend && npx tsc --noEmit

migrate:
	cd backend && uv run alembic upgrade head
