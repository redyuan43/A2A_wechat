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
