"""Слой доступа к данным: все SQL-запросы приложения собраны здесь."""
from typing import Optional

from .database import get_connection

# Белый список колонок, которые можно менять через UPDATE.
# Имена колонок нельзя передать как параметр "?", поэтому берём их только отсюда —
# это защищает динамический UPDATE от SQL-инъекций.
UPDATABLE_COLUMNS = ("title", "description", "priority", "status")


def list_tasks(status: Optional[str], priority: Optional[str], order: str) -> list[dict]:
    """
    Список задач с необязательными фильтрами и сортировкой по дате создания.

    Фильтры собираются динамически: в WHERE попадают только переданные условия,
    значения подставляются через параметры "?". Направление сортировки берётся
    из фиксированного набора (ASC/DESC), а не из пользовательской строки.
    Второй ключ сортировки — id: у задач, созданных в одну секунду,
    created_at совпадает, а id даёт стабильный порядок.
    """
    conditions, params = [], []
    if status:
        conditions.append("status = ?")
        params.append(status)
    if priority:
        conditions.append("priority = ?")
        params.append(priority)

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    direction = "ASC" if order == "asc" else "DESC"

    sql = f"""
        SELECT id, title, description, priority, status, created_at
        FROM tasks
        {where}
        ORDER BY created_at {direction}, id {direction}
    """
    with get_connection() as conn:
        return [dict(row) for row in conn.execute(sql, params)]


def get_task(task_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, title, description, priority, status, created_at FROM tasks WHERE id = ?",
            (task_id,),
        ).fetchone()
    return dict(row) if row else None


def create_task(data: dict) -> dict:
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO tasks (title, description, priority, status) VALUES (?, ?, ?, ?)",
            (data["title"], data.get("description"), data["priority"], data["status"]),
        )
        new_id = cursor.lastrowid
    return get_task(new_id)


def update_task(task_id: int, changes: dict) -> Optional[dict]:
    """
    Обновляет только переданные поля.

    Строит запрос вида: UPDATE tasks SET title = ?, status = ? WHERE id = ?
    Колонки берутся из UPDATABLE_COLUMNS, значения идут параметрами.
    Возвращает None, если задачи с таким id нет (rowcount == 0).
    """
    fields = {k: v for k, v in changes.items() if k in UPDATABLE_COLUMNS}
    if not fields:
        return get_task(task_id)

    set_clause = ", ".join(f"{column} = ?" for column in fields)
    with get_connection() as conn:
        cursor = conn.execute(
            f"UPDATE tasks SET {set_clause} WHERE id = ?",
            (*fields.values(), task_id),
        )
        if cursor.rowcount == 0:
            return None
    return get_task(task_id)


def delete_task(task_id: int) -> bool:
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        return cursor.rowcount > 0


def get_stats() -> dict:
    """
    Статистика для индикатора прогресса — одним запросом, без выборки всех строк.

    COUNT(*) считает все задачи. Для каждого статуса используется условная
    агрегация SUM(CASE WHEN ... THEN 1 ELSE 0 END): строка нужного статуса
    добавляет 1, остальные — 0. COALESCE(..., 0) нужен потому, что на пустой
    таблице SUM возвращает NULL, а не 0.
    """
    sql = """
        SELECT
            COUNT(*)                                                        AS total,
            COALESCE(SUM(CASE WHEN status = 'done'        THEN 1 ELSE 0 END), 0) AS done,
            COALESCE(SUM(CASE WHEN status = 'in_progress' THEN 1 ELSE 0 END), 0) AS in_progress,
            COALESCE(SUM(CASE WHEN status = 'pending'     THEN 1 ELSE 0 END), 0) AS pending
        FROM tasks
    """
    with get_connection() as conn:
        stats = dict(conn.execute(sql).fetchone())
    stats["percent_done"] = round(stats["done"] * 100 / stats["total"]) if stats["total"] else 0
    return stats
