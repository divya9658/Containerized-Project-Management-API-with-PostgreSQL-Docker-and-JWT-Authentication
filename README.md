# Project Management API

A containerized RESTful API for managing Users, Projects, and Tasks, built
with **FastAPI**, **PostgreSQL**, **SQLAlchemy**, and **JWT** authentication.
The codebase follows a strict layered architecture (Controllers → Services →
Repositories → ORM → DB) with the Repository design pattern used to
decouple business logic from data access.

## Architecture

```
Controllers / Routers   (app/routers)     HTTP parsing & validation only
        ↓
Auth Middleware          (app/dependencies.get_current_user)  JWT verification
        ↓
Service Layer            (app/services)   business rules & authorization
        ↓
Repository Layer         (app/repositories)  data access abstraction
        ↓
ORM / SQLAlchemy         (app/models)     entity <-> table mapping
        ↓
PostgreSQL
```

Route handlers never issue raw SQL or ORM queries directly - they call
Service methods, which in turn call Repository methods. This keeps
authorization rules ("does this user own this project?") entirely in the
Service layer, testable in complete isolation from the database (see
`tests/unit/`).

## Tech stack

- **FastAPI** - routing, request validation, dependency injection
- **SQLAlchemy 2.0** - ORM
- **PostgreSQL 15** - persistence
- **python-jose** - JWT signing/verification (HS256)
- **passlib[bcrypt]** - password hashing
- **Docker / docker-compose** - containerized local environment
- **pytest** + **httpx/TestClient** - unit & integration tests

## Getting started (Docker - recommended)

1. Copy the example environment file and adjust values if you like (the
   defaults work out of the box for local development):

   ```bash
   cp .env.example .env
   ```

2. Build and start everything with a single command:

   ```bash
   docker-compose up --build
   ```

   This will:
   - Start a `postgres:15-alpine` container with a persistent named volume
     (`pgdata`), so data survives container restarts.
   - Wait for Postgres to report healthy (`pg_isready`) before starting the
     API container (`depends_on: condition: service_healthy`), avoiding the
     classic "API boots before DB is ready" race condition.
   - Build and start the API container, which automatically creates all
     tables on startup and seeds a demo user/project (see below).

3. The API is now available at `http://localhost:8000`. Interactive docs
   (Swagger UI) are at `http://localhost:8000/docs`.

## Demo / seed credentials

On startup, the application automatically creates one demo user and one
project associated with it (idempotent - it checks for existing data first),
so you can immediately exercise the API:

```
email:    demo@example.com
password: DemoPass123!
```

Set `SEED_DEMO_DATA=false` in `.env` to disable this.

## Running locally without Docker

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

# Point DATABASE_URL at a Postgres instance you have running locally,
# e.g. via `docker run -p 5432:5432 -e POSTGRES_PASSWORD=postgres postgres:15-alpine`
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/project_management
export JWT_SECRET_KEY=dev-secret

uvicorn app.main:app --reload
```

## Running tests

Tests do **not** require Postgres - integration tests spin up an isolated
in-memory SQLite database per test via `tests/conftest.py`.

```bash
pip install -r requirements-dev.txt
pytest
```

- `tests/test_auth.py`, `tests/test_projects.py`, `tests/test_tasks.py` -
  integration tests that exercise the full HTTP request lifecycle: routing,
  JWT middleware, validation, services, repositories, and ORM models
  together, via FastAPI's `TestClient`.
- `tests/unit/` - unit tests for the Service layer with hand-rolled fake
  repositories (no DB, no mocking framework needed), verifying business
  rules and authorization logic in isolation - e.g.
  `ProjectService.update_project()` raising a `ForbiddenError` when the
  caller doesn't own the project.

## API overview

All protected endpoints require an `Authorization: Bearer <token>` header.

| Method | Endpoint                          | Description                              | Auth |
|--------|------------------------------------|-------------------------------------------|------|
| POST   | `/api/auth/register`               | Register a new user                       | No   |
| POST   | `/api/auth/login`                  | Log in, returns a JWT                     | No   |
| GET    | `/api/users/me`                    | Get the current user's profile            | Yes  |
| POST   | `/api/projects`                    | Create a project                          | Yes  |
| GET    | `/api/projects`                    | List projects owned by the caller         | Yes  |
| GET    | `/api/projects/{id}`               | Get a single project (must be owner)      | Yes  |
| PUT    | `/api/projects/{id}`               | Update a project (must be owner)          | Yes  |
| DELETE | `/api/projects/{id}`               | Delete a project + cascade its tasks      | Yes  |
| POST   | `/api/projects/{projectId}/tasks`  | Create a task under a project             | Yes  |
| GET    | `/api/projects/{projectId}/tasks`  | List tasks for a project                  | Yes  |
| GET    | `/api/tasks/{id}`                  | Get a single task (via parent ownership)  | Yes  |
| PUT    | `/api/tasks/{id}`                  | Update a task (via parent ownership)      | Yes  |
| DELETE | `/api/tasks/{id}`                  | Delete a task (via parent ownership)      | Yes  |
| GET    | `/health`                          | Liveness check                            | No   |

### Error format

All business-rule errors (auth failures, not-found, forbidden, conflicts,
validation) return a consistent JSON body:

```json
{ "error": "Human readable message" }
```

Validation errors additionally include a `details` array describing which
fields failed and why.

## Data model

- **User**: `id`, `email` (unique), `password_hash`, `created_at`, `updated_at`
- **Project**: `id`, `name`, `description`, `owner_id` (FK → `users.id`, indexed), timestamps
- **Task**: `id`, `title`, `description`, `status` (native Postgres ENUM: `TODO` / `IN_PROGRESS` / `DONE`), `due_date`, `project_id` (FK → `projects.id`, indexed), timestamps

Foreign keys are defined with `ON DELETE CASCADE` at the database level, and
mirrored with `cascade="all, delete-orphan"` at the ORM/relationship level -
deleting a Project automatically deletes all of its Tasks.

## Notes on schema migrations

For the scope of this project, tables are created automatically on startup
via `Base.metadata.create_all()` rather than versioned migrations. In a real
production environment this would be replaced with a tool like **Alembic**.
