# Task API

## Project Overview
People juggle tasks across notes, chats and sticky notes. The Task API gives a
single, simple service to create, view, update and delete tasks, each with a
title, due date, status and priority, so any app can build on top of it.

## Architecture
```
 Client (Postman / browser / app)
        |  HTTP + JSON
        v
 API Server (FastAPI, main.py)
        |  SQL
        v
 Database (SQLite, tasks.db)
```

## Setup
```bash
[git clone <your-repo-url>](https://github.com/duenaskim/task-api.git)
cd task-api
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```
- Swagger UI (interactive docs): http://127.0.0.1:8000/docs
- OpenAPI JSON: http://127.0.0.1:8000/openapi.json
- Run tests: `pytest -v`

## Endpoints
| Method | URL | Description | Success |
|--------|-----|-------------|---------|
| POST | /api/v1/tasks | Create a task | 201 |
| GET | /api/v1/tasks | List tasks (`?status=todo\|in_progress\|done`) | 200 |
| GET | /api/v1/tasks/{id} | Get one task | 200 |
| PUT | /api/v1/tasks/{id} | Replace a task | 200 |
| DELETE | /api/v1/tasks/{id} | Delete a task | 204 |

### Task fields
`title` (required, 1-100 chars), `description` (optional), `due_date`
(optional, `YYYY-MM-DD`), `status` (`todo` | `in_progress` | `done`, default
`todo`), `priority` (`low` | `medium` | `high`, default `medium`).

### Example
```
POST /api/v1/tasks
{ "title": "Finish API project", "due_date": "2026-12-01", "priority": "high" }

201 Created
{ "id": 1, "title": "Finish API project", "description": null,
  "due_date": "2026-12-01", "status": "todo", "priority": "high" }
```

### Errors
- `404 Not Found`: `{ "detail": "Task 999 not found" }`
- `400 Bad Request`: `{ "detail": "Invalid request", "errors": [ ... ] }`

## API Design Choices
- **`/api/v1` prefix**: allows breaking changes later in `/v2` without breaking existing clients.
- **Plural nouns (`/tasks`)**: the URL names the resource; the HTTP method names the action.
- **Correct status codes**: 201 on create, 204 on delete, 404 for missing, 400 for bad input.
- **PUT replaces the whole task**, keeping behavior simple and predictable.
- **FastAPI**: generates the OpenAPI/Swagger spec automatically from the code, so docs never drift from behavior.
- **SQLite**: zero-setup, file-based database suited to a small project.
