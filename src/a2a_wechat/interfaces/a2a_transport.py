from __future__ import annotations

from dataclasses import dataclass

from a2a_wechat.application.agent_network import AgentNetwork
from a2a_wechat.domain.envelope import TaskRequest, TaskResult


@dataclass(slots=True)
class A2ATransport:
    """Thin adapter for delivering A2A envelopes into the agent network."""

    network: AgentNetwork

    def deliver(self, request: TaskRequest) -> TaskResult:
        return self.network.dispatch(request)
