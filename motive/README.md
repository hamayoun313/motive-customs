# Motive Customs platform (Django)

Quick start for developers. Full docs are in the repository root: `PROJECT_STATUS.md`, `TASKS.md`,
`ARCHITECTURE.md`, `DEPLOYMENT.md`, `TEST_REPORT.md`, `OWNER_GUIDE.md`.

```bash
cp .env.example .env
docker compose up -d                       # Postgres :5433, Mailpit :1025 / http://localhost:8025
uv sync
uv run python manage.py migrate
uv run python manage.py seed_dev           # development only
uv run python manage.py runserver 8001
uv run pytest
```
