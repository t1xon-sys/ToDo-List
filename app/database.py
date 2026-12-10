"""Подключение к SQLite и создание схемы БД."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path


DB_PATH = Path(os.getenv("TODO_DB_PATH", Path(__file__).resolve().parent.parent / "todo.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id          INTEGER PRIMARY KEY,
    title       TEXT NOT NULL,
    description TEXT,
    priority    TEXT CHECK(priority IN ('low','medium','high')) DEFAULT 'medium',
    status      TEXT CHECK(status IN ('pending','in_progress','done')) DEFAULT 'pending',
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Индексы под фильтрацию и сортировку списка задач
CREATE INDEX IF NOT EXISTS idx_tasks_status     ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_priority   ON tasks(priority);
CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON tasks(created_at);
"""


def init_db() -> None:
    """Создаёт таблицу и индексы, если их ещё нет."""
    with get_connection() as conn:
        conn.executescript(SCHEMA)


@contextmanager
def get_connection():
    """Открывает соединение, коммитит при успехе и откатывает при ошибке."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
