import json
from http.server import BaseHTTPRequestHandler, HTTPServer

outbox=[]

class H(BaseHTTPRequestHandler):
    def _send(self,code,obj):
        b=json.dumps(obj,ensure_ascii=False).encode(); self.send_response(code); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path=='/im/outbox': return self._send(200,outbox)
        if self.path=='/.well-known/agent-card.json': return self._send(200,{"agent_id":"agentB","send":"/message:send","stream":"/message:stream","task":"/tasks/{id}"})
        return self._send(404,{"error":"not found"})
    def do_POST(self):
        l=int(self.headers.get('Content-Length','0')); d=json.loads(self.rfile.read(l) or b'{}')
        if self.path=='/message:send':
            p=d.get('payload',{})
            outbox.append({"user_id":p.get('target_user'),"session_id":f"sess-{p.get('target_user')}","text":f"[from {p.get('from_user')}] {p.get('text')}"})
            return self._send(200,{"ok":True,"delivered_to_user":p.get('target_user')})
        if self.path=='/message:stream': return self._send(200,{"ok":True,"todo":"reserved"})
        return self._send(404,{"error":"not found"})

HTTPServer(('127.0.0.1',18002),H).serve_forever()
