from __future__ import annotations

from typing import Protocol

from a2a_wechat.domain.message import InboundMessage, OutboundMessage


class IMAdapter(Protocol):
    """Boundary adapter for IM channels."""

    def receive(self) -> InboundMessage:
        ...

    def send(self, message: OutboundMessage) -> None:
        ...
