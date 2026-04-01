from __future__ import annotations

from typing import Protocol

from a2a_wechat.domain.envelope import TaskRequest, TaskResult


class Agent(Protocol):
    """Application service interface for an agent."""

    @property
    def agent_id(self) -> str:
        ...

    def handle(self, request: TaskRequest) -> TaskResult:
        ...
