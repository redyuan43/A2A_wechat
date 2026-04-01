from dataclasses import dataclass, field
from collections import deque
import httpx
from .domain import Task, Envelope


@dataclass
class MemoryTaskStore:
    data: dict[str, Task] = field(default_factory=dict)

    def save_task(self, task: Task) -> None:
        self.data[task.task_id] = task

    def load_task(self, task_id: str) -> Task | None:
        return self.data.get(task_id)


@dataclass
class MemoryIMAdapter:
    owner_user_id: str
    outbox: list[dict] = field(default_factory=list)

    def send(self, user_id: str, session_id: str, text: str) -> None:
        if user_id != self.owner_user_id:
            raise PermissionError("IM cannot send to other users")
        self.outbox.append({"user_id": user_id, "session_id": session_id, "text": text})


@dataclass
class MemoryJetStreamLike:
    outbox: deque[Envelope] = field(default_factory=deque)
    inflight: dict[str, Envelope] = field(default_factory=dict)
    dead: list[Envelope] = field(default_factory=list)
    max_retry: int = 2

    def put(self, env: Envelope):
        self.outbox.append(env)

    def pop(self) -> Envelope | None:
        if not self.outbox:
            return None
        env = self.outbox.popleft()
        self.inflight[env.message_id] = env
        return env

    def ack(self, message_id: str):
        self.inflight.pop(message_id, None)

    def retry(self, message_id: str):
        env = self.inflight.pop(message_id, None)
        if not env:
            return
        env.retry_count += 1
        if env.retry_count > self.max_retry:
            self.dead.append(env)
        else:
            self.outbox.append(env)


@dataclass
class HttpAgentNetwork:
    endpoints: dict[str, str]
    mq: MemoryJetStreamLike

    def send_to_agent(self, envelope: Envelope) -> dict:
        self.mq.put(envelope)
        env = self.mq.pop()
        if not env:
            return {"ok": False, "error": "empty queue"}

        try:
            with httpx.Client(timeout=3.0) as c:
                r = c.post(f"{self.endpoints[env.to_agent]}/message:send", json={
                    "message_id": env.message_id,
                    "from_agent": env.from_agent,
                    "to_agent": env.to_agent,
                    "msg_type": env.msg_type,
                    "payload": env.payload,
                    "trace_id": env.trace_id,
                    "retry_count": env.retry_count,
                })
                r.raise_for_status()
                self.mq.ack(env.message_id)
                return {"ok": True, "data": r.json()}
        except Exception as e:
            self.mq.retry(env.message_id)
            return {"ok": False, "error": str(e)}
