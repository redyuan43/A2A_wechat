from __future__ import annotations

from dataclasses import dataclass, field

from a2a_wechat.domain.message import InboundMessage, OutboundMessage
from a2a_wechat.interfaces.im_adapter import IMAdapter


@dataclass(slots=True)
class WeChatAdapter(IMAdapter):
    """Demo WeChat adapter backed by in-memory queues."""

    inbound_queue: list[InboundMessage] = field(default_factory=list)
    outbound_queue: list[OutboundMessage] = field(default_factory=list)

    def receive(self) -> InboundMessage:
        if not self.inbound_queue:
            raise RuntimeError("No inbound message available")
        return self.inbound_queue.pop(0)

    def send(self, message: OutboundMessage) -> None:
        self.outbound_queue.append(message)
