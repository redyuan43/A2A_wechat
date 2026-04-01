from __future__ import annotations

from dataclasses import dataclass

from a2a_wechat.application.agent import Agent
from a2a_wechat.application.agent_network import AgentNetwork
from a2a_wechat.application.agent_registry import AgentRegistry
from a2a_wechat.domain.envelope import TaskRequest, TaskResult
from a2a_wechat.domain.task import Task
from a2a_wechat.infrastructure.audit_log import AuditEvent, AuditLog
from a2a_wechat.infrastructure.task_store import TaskStore


class InMemoryTaskStore(TaskStore):
    def __init__(self) -> None:
        self._tasks: dict[str, Task] = {}

    def save(self, task: Task) -> None:
        self._tasks[task.task_id] = task

    def get(self, task_id: str) -> Task | None:
        return self._tasks.get(task_id)


class InMemoryAuditLog(AuditLog):
    def __init__(self) -> None:
        self.events: list[AuditEvent] = []

    def record(self, event: AuditEvent) -> None:
        self.events.append(event)


class InMemoryAgentRegistry(AgentRegistry):
    def __init__(self) -> None:
        self._agents: dict[str, Agent] = {}

    def register(self, agent: Agent) -> None:
        self._agents[agent.agent_id] = agent

    def get(self, agent_id: str) -> Agent | None:
        return self._agents.get(agent_id)


@dataclass(slots=True)
class InMemoryAgentNetwork(AgentNetwork):
    registry: AgentRegistry

    def dispatch(self, request: TaskRequest) -> TaskResult:
        agent = self.registry.get(request.envelope.target)
        if agent is None:
            return TaskResult(
                envelope=request.envelope,
                task_id=request.envelope.message_id,
                success=False,
                error=f"Agent '{request.envelope.target}' not found",
            )
        return agent.handle(request)
