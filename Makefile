.PHONY: backend frontend compose-up compose-down test lint

backend:
	cd backend && poetry run uvicorn app.main:app --reload

frontend:
	cd frontend && npm run dev -- --host

compose-up:
	cd infra && docker compose up --build

compose-down:
	cd infra && docker compose down

test:
	cd backend && poetry run pytest -q
	cd frontend && npm run test

lint:
	cd backend && poetry run ruff check .
	cd frontend && npm run lint
