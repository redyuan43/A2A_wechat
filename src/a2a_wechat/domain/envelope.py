from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True, slots=True)
class Envelope:
    """Generic wrapper for A2A messages."""

    message_id: str
    source: str
    target: str
    trace_id: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True, slots=True)
class TaskRequest:
    envelope: Envelope
    task_type: str
    payload: dict[str, Any]


@dataclass(frozen=True, slots=True)
class TaskResult:
    envelope: Envelope
    task_id: str
    success: bool
    output: dict[str, Any] | None = None
    error: str | None = None
