from __future__ import annotations

from typing import Protocol

from a2a_wechat.application.agent import Agent


class AgentRegistry(Protocol):
    """Registry abstraction for agent discovery."""

    def register(self, agent: Agent) -> None:
        ...

    def get(self, agent_id: str) -> Agent | None:
        ...
