"""Единый формат ошибок API: {"error": {"code": ..., "message": ..., "details": [...]}}."""
import logging
import sqlite3

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("todo")


FIELD_NAMES = {
    "title": "Название",
    "description": "Описание",
    "priority": "Приоритет",
    "status": "Статус",
    "order": "Сортировка",
    "task_id": "ID задачи",
}


def error_response(code: int, message: str, details: list | None = None) -> JSONResponse:
    body = {"error": {"code": code, "message": message}}
    if details:
        body["error"]["details"] = details
    return JSONResponse(status_code=code, content=body)


def _humanize(error: dict) -> str:
    """Переводит ошибку Pydantic в короткое сообщение на русском."""
    field = str(error["loc"][-1]) if error.get("loc") else ""
    name = FIELD_NAMES.get(field, field)
    kind = error.get("type", "")
    ctx = error.get("ctx") or {}

    if kind == "missing":
        return f"{name}: обязательное поле"
    if kind == "string_too_long":
        return f"{name}: не длиннее {ctx.get('max_length')} символов"
    if kind == "literal_error":
        return f"{name}: допустимые значения — {ctx.get('expected')}"
    if kind == "extra_forbidden":
        return f"Неизвестное поле «{field}»"
    if kind in ("int_parsing", "int_type"):
        return f"{name}: ожидается целое число"
    if kind == "json_invalid":
        return "Некорректный JSON в теле запроса"
    if kind == "value_error":
        return f"{name}: {str(error.get('msg', '')).removeprefix('Value error, ')}"
    return f"{name}: {error.get('msg', 'некорректное значение')}"


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def validation_handler(_: Request, exc: RequestValidationError):
        details = [_humanize(e) for e in exc.errors()]
        return error_response(400, "Некорректные данные запроса", details)

    @app.exception_handler(StarletteHTTPException)
    async def http_handler(_: Request, exc: StarletteHTTPException):
        message = exc.detail if isinstance(exc.detail, str) else "Ошибка запроса"
        if exc.status_code == 404 and message == "Not Found":
            message = "Ресурс не найден"
        return error_response(exc.status_code, message)

    @app.exception_handler(sqlite3.IntegrityError)
    async def integrity_handler(_: Request, exc: sqlite3.IntegrityError):

        return error_response(400, "Данные не прошли проверку базы данных")

    @app.exception_handler(Exception)
    async def unhandled_handler(_: Request, exc: Exception):
        logger.exception("Необработанная ошибка: %s", exc)
        return error_response(500, "Внутренняя ошибка сервера. Попробуйте позже")
