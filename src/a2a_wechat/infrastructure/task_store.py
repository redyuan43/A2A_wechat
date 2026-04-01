from __future__ import annotations

from typing import Protocol

from a2a_wechat.domain.task import Task


class TaskStore(Protocol):
    """Persistence port for task entities."""

    def save(self, task: Task) -> None:
        ...

    def get(self, task_id: str) -> Task | None:
        ...
