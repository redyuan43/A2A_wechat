from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


def now_utc():
    return datetime.now(timezone.utc)


class TaskStatus(str, Enum):
    PENDING = "pending"
    DISPATCHED = "dispatched"
    ACKED = "acked"
    FAILED = "failed"


@dataclass(slots=True)
class Envelope:
    message_id: str
    from_agent: str
    to_agent: str
    msg_type: str
    payload: dict[str, Any]
    trace_id: str
    created_at: datetime = field(default_factory=now_utc)
    retry_count: int = 0


@dataclass(slots=True)
class Task:
    task_id: str
    requester_agent: str
    target_agent: str
    status: TaskStatus = TaskStatus.PENDING
    error: str | None = None

    @classmethod
    def create(cls, requester_agent: str, target_agent: str) -> "Task":
        return cls(task_id=str(uuid4()), requester_agent=requester_agent, target_agent=target_agent)
