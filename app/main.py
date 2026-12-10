"""Точка входа FastAPI: маршруты API и раздача статики."""
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Path as PathParam, Query, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import repository as repo
from .database import init_db
from .errors import register_error_handlers
from .schemas import Priority, Stats, Status, Task, TaskCreate, TaskUpdate

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="ToDo API", version="1.0.0", lifespan=lifespan)
register_error_handlers(app)

TaskId = PathParam(..., ge=1, description="ID задачи")


def _get_or_404(task_id: int) -> dict:
    task = repo.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Задача с id={task_id} не найдена")
    return task


@app.get("/api/tasks", response_model=list[Task], tags=["tasks"])
def list_tasks(
    status: Optional[Status] = Query(None, description="Фильтр по статусу"),
    priority: Optional[Priority] = Query(None, description="Фильтр по приоритету"),
    order: Literal["asc", "desc"] = Query("desc", description="Сортировка по дате создания"),
):
    return repo.list_tasks(status, priority, order)


@app.get("/api/tasks/stats", response_model=Stats, tags=["tasks"])
def tasks_stats():
    return repo.get_stats()


@app.get("/api/tasks/{task_id}", response_model=Task, tags=["tasks"])
def get_task(task_id: int = TaskId):
    return _get_or_404(task_id)


@app.post("/api/tasks", response_model=Task, status_code=201, tags=["tasks"])
def create_task(payload: TaskCreate):
    return repo.create_task(payload.model_dump())


@app.put("/api/tasks/{task_id}", response_model=Task, tags=["tasks"])
def replace_task(payload: TaskCreate, task_id: int = TaskId):
    """Полное обновление: передаются все поля задачи."""
    _get_or_404(task_id)
    return repo.update_task(task_id, payload.model_dump())


@app.patch("/api/tasks/{task_id}", response_model=Task, tags=["tasks"])
def patch_task(payload: TaskUpdate, task_id: int = TaskId):
    """Частичное обновление, например только статус."""
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("title", "") is None:
        raise HTTPException(status_code=400, detail="Название не может быть пустым")
    for field in ("priority", "status"):
        if field in changes and changes[field] is None:
            raise HTTPException(status_code=400, detail=f"Поле {field} не может быть null")
    task = repo.update_task(task_id, changes)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Задача с id={task_id} не найдена")
    return task


@app.delete("/api/tasks/{task_id}", status_code=204, tags=["tasks"])
def delete_task(task_id: int = TaskId):
    if not repo.delete_task(task_id):
        raise HTTPException(status_code=404, detail=f"Задача с id={task_id} не найдена")
    return Response(status_code=204)



app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/sw.js", include_in_schema=False)
def service_worker():
    """Service Worker отдаётся из корня сайта, чтобы управлять всеми адресами."""
    return FileResponse(
        STATIC_DIR / "sw.js",
        media_type="application/javascript",
        headers={"Cache-Control": "no-cache"},
    )
