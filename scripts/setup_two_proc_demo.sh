#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEMO_DIR="$ROOT_DIR/two_proc_demo"

mkdir -p "$DEMO_DIR/src/common" "$DEMO_DIR/src/agent_a_service" "$DEMO_DIR/src/agent_b_service"

cat > "$DEMO_DIR/src/common/__init__.py" <<'PY'
PY

cat > "$DEMO_DIR/src/agent_a_service/__init__.py" <<'PY'
PY

cat > "$DEMO_DIR/src/agent_b_service/__init__.py" <<'PY'
PY

cat > "$DEMO_DIR/src/common/domain.py" <<'PY'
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
PY

cat > "$DEMO_DIR/src/common/infra_memory.py" <<'PY'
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
PY

cat > "$DEMO_DIR/src/agent_b_service/app.py" <<'PY'
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from common.infra_memory import MemoryIMAdapter

im_b = MemoryIMAdapter(owner_user_id="userB")
app = FastAPI(title="agentB-service")


class MessageSendReq(BaseModel):
    message_id: str
    from_agent: str
    to_agent: str
    msg_type: str
    payload: dict
    trace_id: str
    retry_count: int = 0


@app.get("/.well-known/agent-card.json")
def card():
    return {"agent_id": "agentB", "send": "/message:send", "stream": "/message:stream", "task": "/tasks/{id}"}


@app.post("/message:send")
def message_send(req: MessageSendReq):
    if req.to_agent != "agentB":
        raise HTTPException(400, "wrong target")
    target_user = req.payload["target_user"]
    text = req.payload["text"]
    from_user = req.payload["from_user"]
    im_b.send(user_id=target_user, session_id=f"sess-{target_user}", text=f"[from {from_user}] {text}")
    return {"ok": True, "delivered_to_user": target_user}


@app.post("/message:stream")
def stream_reserved():
    return {"ok": True, "todo": "reserved"}


@app.get("/im/outbox")
def outbox():
    return im_b.outbox
PY

cat > "$DEMO_DIR/src/agent_b_service/main.py" <<'PY'
import uvicorn

if __name__ == "__main__":
    uvicorn.run("agent_b_service.app:app", host="127.0.0.1", port=8002, reload=False)
PY

cat > "$DEMO_DIR/src/agent_a_service/app.py" <<'PY'
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from uuid import uuid4

from common.domain import Envelope, Task, TaskStatus
from common.infra_memory import MemoryTaskStore, MemoryJetStreamLike, HttpAgentNetwork

app = FastAPI(title="agentA-service")
store = MemoryTaskStore()
network = HttpAgentNetwork(endpoints={"agentB": "http://127.0.0.1:8002"}, mq=MemoryJetStreamLike())


class InReq(BaseModel):
    user_id: str
    text: str
    session_id: str | None = None


@app.get("/.well-known/agent-card.json")
def card():
    return {"agent_id": "agentA", "send": "/message:send", "stream": "/message:stream", "task": "/tasks/{id}"}


@app.post("/im/receive")
def receive_from_user(req: InReq):
    if not req.text.startswith("to:"):
        raise HTTPException(400, "format: to:userB hello")

    head, body = req.text.split(" ", 1)
    target_user = head.replace("to:", "")
    target_agent = "agentB" if target_user == "userB" else None
    if not target_agent:
        raise HTTPException(404, "target user not bound")

    task = Task.create(requester_agent="agentA", target_agent=target_agent)
    task.status = TaskStatus.DISPATCHED
    store.save_task(task)

    env = Envelope(
        message_id=task.task_id,
        from_agent="agentA",
        to_agent="agentB",
        msg_type="user_forward",
        payload={"target_user": target_user, "text": body, "from_user": req.user_id},
        trace_id=str(uuid4()),
    )

    ret = network.send_to_agent(env)
    task.status = TaskStatus.ACKED if ret["ok"] else TaskStatus.FAILED
    task.error = None if ret["ok"] else ret["error"]
    store.save_task(task)

    return {"ok": ret["ok"], "task_id": task.task_id, "network": ret}


@app.get("/tasks/{task_id}")
def task_status(task_id: str):
    t = store.load_task(task_id)
    if not t:
        raise HTTPException(404, "not found")
    return {"task_id": t.task_id, "status": t.status, "error": t.error}


@app.post("/message:send")
def send_reserved():
    return {"ok": True, "todo": "reserved for upstream agent"}
PY

cat > "$DEMO_DIR/src/agent_a_service/main.py" <<'PY'
import uvicorn

if __name__ == "__main__":
    uvicorn.run("agent_a_service.app:app", host="127.0.0.1", port=8001, reload=False)
PY

echo "Generated demo at $DEMO_DIR"
