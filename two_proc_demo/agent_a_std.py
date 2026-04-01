import json, uuid, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

tasks={}

def post(url,obj):
    req=urllib.request.Request(url,data=json.dumps(obj,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=3) as r:
        return json.loads(r.read().decode())

class H(BaseHTTPRequestHandler):
    def _send(self,code,obj):
        b=json.dumps(obj,ensure_ascii=False).encode(); self.send_response(code); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path.startswith('/tasks/'):
            tid=self.path.split('/')[-1]; t=tasks.get(tid)
            return self._send(200,t) if t else self._send(404,{"error":"not found"})
        if self.path=='/.well-known/agent-card.json': return self._send(200,{"agent_id":"agentA","send":"/message:send","stream":"/message:stream","task":"/tasks/{id}"})
        return self._send(404,{"error":"not found"})
    def do_POST(self):
        l=int(self.headers.get('Content-Length','0')); d=json.loads(self.rfile.read(l) or b'{}')
        if self.path=='/im/receive':
            txt=d.get('text','')
            if not txt.startswith('to:userB '): return self._send(400,{"error":"format: to:userB hello"})
            body=txt.split(' ',1)[1]; tid=str(uuid.uuid4())
            tasks[tid]={"task_id":tid,"status":"dispatched","error":None}
            resp=post('http://127.0.0.1:18002/message:send',{"message_id":tid,"from_agent":"agentA","to_agent":"agentB","msg_type":"user_forward","payload":{"target_user":"userB","text":body,"from_user":d.get('user_id')},"trace_id":str(uuid.uuid4()),"retry_count":0})
            tasks[tid]["status"]='acked' if resp.get('ok') else 'failed'
            return self._send(200,{"ok":True,"task_id":tid,"network":resp})
        if self.path=='/message:send': return self._send(200,{"ok":True,"todo":"reserved"})
        return self._send(404,{"error":"not found"})

HTTPServer(('127.0.0.1',18001),H).serve_forever()
