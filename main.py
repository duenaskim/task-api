"""Task API: a simple RESTful to-do service built with FastAPI + SQLite.

Run:   uvicorn main:app --reload
Docs:  http://127.0.0.1:8000/docs  (Swagger UI, auto-generated OpenAPI)
"""
import os
import sqlite3
from contextlib import contextmanager
from datetime import date
from enum import Enum
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

DB_PATH = os.environ.get("TASKS_DB", "tasks.db")


# ---------- Schemas ----------
class Status(str, Enum):
    todo = "todo"
    in_progress = "in_progress"
    done = "done"


class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class TaskIn(BaseModel):
    """Request body for creating or replacing a task."""
    title: str = Field(..., min_length=1, max_length=100, examples=["Finish API project"])
    description: Optional[str] = Field(None, max_length=500)
    due_date: Optional[date] = Field(None, examples=["2026-12-01"])
    status: Status = Status.todo
    priority: Priority = Priority.medium


class Task(TaskIn):
    """Task as returned by the API."""
    id: int


class ErrorResponse(BaseModel):
    detail: str


# ---------- Database ----------
@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                due_date TEXT,
                status TEXT NOT NULL DEFAULT 'todo',
                priority TEXT NOT NULL DEFAULT 'medium'
            )"""
        )


def _params(t: TaskIn):
    return (
        t.title,
        t.description,
        t.due_date.isoformat() if t.due_date else None,
        t.status.value,
        t.priority.value,
    )


# ---------- App ----------
app = FastAPI(
    title="Task API",
    version="1.0.0",
    description="A simple RESTful API for managing tasks (CRUD).",
)
init_db()


@app.exception_handler(RequestValidationError)
async def validation_handler(request, exc):
    """Return 400 (not FastAPI's default 422) for invalid request bodies."""
    return JSONResponse(
        status_code=400,
        content={"detail": "Invalid request", "errors": jsonable_encoder(exc.errors())},
    )


NOT_FOUND = {404: {"model": ErrorResponse, "description": "Task not found"}}
BAD_REQUEST = {400: {"description": "Invalid request body or parameters"}}


@app.post("/api/v1/tasks", response_model=Task, status_code=201,
          responses=BAD_REQUEST, tags=["Tasks"], summary="Create a task")
def create_task(task: TaskIn):
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO tasks (title, description, due_date, status, priority) "
            "VALUES (?, ?, ?, ?, ?)", _params(task))
        new_id = cur.lastrowid
    return Task(id=new_id, **task.model_dump())


@app.get("/api/v1/tasks", response_model=List[Task], responses=BAD_REQUEST,
         tags=["Tasks"], summary="List tasks (optionally filter by status)")
def list_tasks(status: Optional[Status] = Query(None)):
    sql, args = "SELECT * FROM tasks", ()
    if status:
        sql, args = sql + " WHERE status = ?", (status.value,)
    with get_db() as conn:
        rows = conn.execute(sql + " ORDER BY id", args).fetchall()
    return [dict(r) for r in rows]


@app.get("/api/v1/tasks/{task_id}", response_model=Task, responses={**NOT_FOUND, **BAD_REQUEST},
         tags=["Tasks"], summary="Get one task")
def get_task(task_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    return dict(row)


@app.put("/api/v1/tasks/{task_id}", response_model=Task, responses={**NOT_FOUND, **BAD_REQUEST},
         tags=["Tasks"], summary="Replace a task")
def update_task(task_id: int, task: TaskIn):
    with get_db() as conn:
        cur = conn.execute(
            "UPDATE tasks SET title=?, description=?, due_date=?, status=?, priority=? "
            "WHERE id=?", _params(task) + (task_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    return Task(id=task_id, **task.model_dump())


@app.delete("/api/v1/tasks/{task_id}", status_code=204, responses={**NOT_FOUND, **BAD_REQUEST},
            tags=["Tasks"], summary="Delete a task")
def delete_task(task_id: int):
    with get_db() as conn:
        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
