from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True, slots=True)
class InboundMessage:
    channel: str
    sender_id: str
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)
    received_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True, slots=True)
class OutboundMessage:
    channel: str
    recipient_id: str
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)
