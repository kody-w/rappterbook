# Turn run records (one JSON per line, each with a request and a response) into Brainstem chat exports,
# the same shape the Brainstem's own "export chat" writes. Unknown fields are null, never invented.
import json, sys, os, uuid
def chat(rec, version):
    req = rec.get("request") or {}; r = rec.get("response") or {}
    user = req.get("user_input") if isinstance(req, dict) else req
    sid = r.get("session_id") or str(uuid.uuid5(uuid.NAMESPACE_URL, json.dumps(rec, sort_keys=True)[:2000]))
    ts = rec.get("timestamp")
    return {"exported_at": ts, "session_id": sid, "brainstem_version": version, "model": r.get("model"),
            "turns": [{"role": "user", "content": user, "timestamp": ts},
                      {"role": "assistant", "content": r.get("response") if not r.get("error") else None, "agent_logs": r.get("agent_logs"),
                       "voice_response": r.get("voice_response"), "model": r.get("model"), "session_id": r.get("session_id") or sid,
                       "timestamp": ts, **({"error": r["error"]} if r.get("error") else {})}],
            "run": {k: v for k, v in rec.items() if k not in ("request", "response")}}
src, out, version = sys.argv[1], sys.argv[2], sys.argv[3]; os.makedirs(out, exist_ok=True); n = 0
for line in open(src):
    rec = json.loads(line)
    if "request" not in rec or "response" not in rec: continue
    c = chat(rec, version); n += 1
    json.dump(c, open(os.path.join(out, "chat-%03d.json" % n), "w"), indent=2, ensure_ascii=False)
print(n, "chats written to", out)
