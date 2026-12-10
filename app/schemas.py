"""Pydantic-схемы: серверная валидация входных данных и формат ответов."""
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

Priority = Literal["low", "medium", "high"]
Status = Literal["pending", "in_progress", "done"]

TITLE_MAX = 200
DESCRIPTION_MAX = 2000


class _TaskFields(BaseModel):
    """Общие правила для полей задачи — описаны один раз и переиспользуются."""

    model_config = ConfigDict(extra="forbid")  

    @field_validator("title", check_fields=False)
    @classmethod
    def title_not_blank(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("не может быть пустым")
        return value

    @field_validator("description", check_fields=False)
    @classmethod
    def normalize_description(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        return value or None


class TaskCreate(_TaskFields):
    title: str = Field(..., max_length=TITLE_MAX)
    description: Optional[str] = Field(None, max_length=DESCRIPTION_MAX)
    priority: Priority = "medium"
    status: Status = "pending"


class TaskUpdate(_TaskFields):
    """Частичное обновление (PATCH): передаются только изменяемые поля."""

    title: Optional[str] = Field(None, max_length=TITLE_MAX)
    description: Optional[str] = Field(None, max_length=DESCRIPTION_MAX)
    priority: Optional[Priority] = None
    status: Optional[Status] = None


class Task(BaseModel):
    id: int
    title: str
    description: Optional[str]
    priority: Priority
    status: Status
    created_at: str


class Stats(BaseModel):
    total: int
    done: int
    in_progress: int
    pending: int
    percent_done: int
