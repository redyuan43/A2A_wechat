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
