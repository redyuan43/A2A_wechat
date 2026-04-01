from __future__ import annotations

from typing import Protocol

from a2a_wechat.domain.envelope import TaskRequest, TaskResult


class AgentNetwork(Protocol):
    """Routes requests to the right agent."""

    def dispatch(self, request: TaskRequest) -> TaskResult:
        ...
