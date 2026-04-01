#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python agent_b_std.py > /tmp/agentb_std.log 2>&1 & B=$!
python agent_a_std.py > /tmp/agenta_std.log 2>&1 & A=$!
sleep 1
RESP=$(curl -s -X POST http://127.0.0.1:18001/im/receive -H 'Content-Type: application/json' -d '{"user_id":"userA","text":"to:userB 你好B"}')
echo "$RESP"
TASK_ID=$(python -c 'import json,sys; print(json.loads(sys.argv[1])["task_id"])' "$RESP")
curl -s "http://127.0.0.1:18001/tasks/$TASK_ID"; echo
curl -s http://127.0.0.1:18002/im/outbox; echo
kill $A $B
wait $A 2>/dev/null || true
wait $B 2>/dev/null || true
