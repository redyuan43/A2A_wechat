from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4

from a2a_wechat.application.agent import Agent
from a2a_wechat.domain.envelope import Envelope, TaskRequest, TaskResult
from a2a_wechat.domain.message import InboundMessage, OutboundMessage
from a2a_wechat.domain.task import Task
from a2a_wechat.infrastructure.audit_log import AuditEvent
from a2a_wechat.infrastructure.in_memory_components import (
    InMemoryAgentNetwork,
    InMemoryAgentRegistry,
    InMemoryAuditLog,
    InMemoryTaskStore,
)
from a2a_wechat.interfaces.a2a_transport import A2ATransport
from a2a_wechat.interfaces.wechat_adapter import WeChatAdapter


@dataclass(slots=True)
class EchoAgent(Agent):
    agent_id: str

    def handle(self, request: TaskRequest) -> TaskResult:
        text = str(request.payload.get("text", ""))
        return TaskResult(
            envelope=request.envelope,
            task_id=request.envelope.message_id,
            success=True,
            output={"reply": f"echo: {text}"},
        )


def bootstrap() -> tuple[WeChatAdapter, A2ATransport, InMemoryTaskStore, InMemoryAuditLog]:
    store = InMemoryTaskStore()
    audit_log = InMemoryAuditLog()
    registry = InMemoryAgentRegistry()
    network = InMemoryAgentNetwork(registry=registry)
    transport = A2ATransport(network=network)
    wechat = WeChatAdapter()

    registry.register(EchoAgent(agent_id="echo-agent"))
    return wechat, transport, store, audit_log


def run_demo() -> None:
    wechat, transport, store, audit_log = bootstrap()

    inbound = InboundMessage(channel="wechat", sender_id="user-1", content="hello")
    wechat.inbound_queue.append(inbound)

    received = wechat.receive()
    task = Task.create(agent_id="echo-agent", payload={"text": received.content})
    store.save(task)

    envelope = Envelope(
        message_id=task.task_id,
        source="wechat",
        target=task.agent_id,
        trace_id=str(uuid4()),
    )
    request = TaskRequest(envelope=envelope, task_type="echo", payload=task.payload)

    task.mark_running()
    result = transport.deliver(request)
    if result.success:
        task.mark_succeeded(result.output or {})
        message = OutboundMessage(
            channel="wechat",
            recipient_id=received.sender_id,
            content=result.output.get("reply", "") if result.output else "",
        )
        wechat.send(message)
    else:
        task.mark_failed(result.error or "Unknown error")

    store.save(task)
    audit_log.record(
        AuditEvent(
            event_type="task_completed",
            payload={
                "task_id": task.task_id,
                "status": task.status.value,
                "outbound_count": len(wechat.outbound_queue),
            },
        )
    )


if __name__ == "__main__":
    run_demo()
