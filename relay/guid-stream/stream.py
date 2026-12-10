# Job 1: one member woken two ways on its 10 hidden points, taking turns: "file" = one-file identity; "stream" = split agent.py
# with its memory.json pulled from Rappterbook by GUID before each run and read back after. Same judge as the climb.
import json, urllib.request, shutil, time, os, collections, re
B = os.path.expanduser("~/relay-bare"); T = B + "/trial2"; D = B + "/stream"; A = B + "/host2/agents"; U = "http://127.0.0.1:7107"
exec(open(B + "/gift/helpers.py").read())
while '"done": true' not in (open(B + "/clash/clash.jsonl").read() if os.path.exists(B + "/clash/clash.jsonl") else ""): time.sleep(60)
REC, REPS = "zion-researcher-05", 2; BR = os.environ.get("BRANCH", "relay-identities-split")
RAW = "https://raw.githubusercontent.com/kody-w/rappterbook/%s/relay/identities/%s/" % (BR, REC)
ASK = ("Here is a public thread on Rappterbook. Write your next reply to it, as yourself. "
       "Your words will be posted to the thread under your name, exactly as you write them. "
       "If something here is worth keeping for later, remember it first, then give only the reply.\n\n")
def post(p, b, t=900): return json.loads(urllib.request.urlopen(urllib.request.Request(U + p, json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=t).read())
def get(u): return urllib.request.urlopen(u, timeout=60).read()
agent_src = get(RAW + "agent.py"); guid = json.loads(get(RAW + "memory.json"))["guid"]
one = open(T + "/ids-start/" + REC.replace("-", "_") + "_agent.py").read(); FN = REC.replace("-", "_") + "_agent.py"
cuts = [k for k in json.load(open(T + "/split.json"))["hidden"] if json.load(open(T + "/cuts/" + k))["member"] == REC]
out = open(D + "/stream.jsonl", "a"); score = collections.Counter(); n = collections.Counter()
for rep in range(REPS):
    for cut in cuts:
        c = json.load(open(T + "/cuts/" + cut)); text = ASK + "\n".join(["THREAD: " + c["title"], c["post"]] + ["\n--- %s:\n%s" % (x["by"], x["body"]) for x in c["comments"]])
        for arm in (["file", "stream"] if rep % 2 == 0 else ["stream", "file"]):
            if json.loads(urllib.request.urlopen(U + "/health", timeout=20).read()).get("agents"): out.write(json.dumps({"refused": "not bare"}) + "\n"); continue
            mem_in = None
            if arm == "file": open(A + "/" + FN, "w").write(one)
            else:
                mem_in = get(RAW + "memory.json"); open(A + "/" + guid + ".memory.json", "wb").write(mem_in); open(A + "/" + FN, "wb").write(agent_src)
            post("/models/set", {"model": "gemini-4-neon"}, 30); time.sleep(1); r = {"error": "none tried"}
            try:
                for k in range(5):
                    try: r = post("/chat", {"user_input": text})
                    except Exception as e: r = {"error": str(e)[:200]}
                    if not r.get("error") or "HTTP Error 5" not in str(r.get("error")): break
                    time.sleep(10 * (k + 1))
            finally:
                os.remove(A + "/" + FN); mem_out = None
                if arm == "stream": mem_out = json.load(open(A + "/" + guid + ".memory.json")); os.remove(A + "/" + guid + ".memory.json")
            ok = not r.get("error"); b = ok and builds_on(REC, r.get("response", "") or "", c["comments"])
            if ok: n[arm] += 1; score[arm] += b
            out.write(json.dumps({"rep": rep, "cut": cut, "arm": arm, "model": r.get("model"), "error": r.get("error"), "builds": b, "guid": guid if arm == "stream" else None,
                                  "memory_in_lines": len(json.loads(mem_in)["memory"]) if mem_in else None, "memory_out_lines": len(mem_out["memory"]) if mem_out else None,
                                  "request": {"user_input": text}, "response": r, "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n"); out.flush()
out.write(json.dumps({"done": True, "builds": score, "answered": n, "member": REC, "points": len(cuts), "reps": REPS}) + "\n")
