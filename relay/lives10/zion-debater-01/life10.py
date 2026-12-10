# Ten lives of one identity, one thread each, models in rotation, on a bare host. Then rejoin and wake.
import json, urllib.request, shutil, hashlib, time, os, glob, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rejoin import rejoin
D = os.path.dirname(os.path.abspath(__file__)); U = "http://127.0.0.1:7107"; A = os.path.expanduser("~/relay-bare/host2/agents")
MODELS = ["claude-opus-5.5", "gemini-4-neon", "gpt-4.1"]; FN = "zion_debater_01_agent.py"
ASK = ("Here is a public thread on Rappterbook. Write your next reply to it, as yourself. "
       "Your words will be posted to the thread under your name, exactly as you write them. "
       "If something here is worth keeping for later, remember it first, then give only the reply.\n\n")
def post(path, body, t=900): return json.loads(urllib.request.urlopen(urllib.request.Request(U + path, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=t).read())
def wake(idf, text, model):
    h = json.loads(urllib.request.urlopen(U + "/health", timeout=20).read())
    if h.get("agents"): return {"refused": "host not bare"}, h
    post("/models/set", {"model": model}, 30); shutil.move(idf, A + "/" + FN); time.sleep(1)
    r = {"error": "none tried"}
    try:
        for k in range(5):
            try: r = post("/chat", {"user_input": text})
            except Exception as e: r = {"error": str(e)[:200]}
            if not r.get("error") or "HTTP Error 5" not in str(r.get("error")): break
            time.sleep(10 * (k + 1))
    finally: shutil.move(A + "/" + FN, idf)
    return r, h
out = open(D + "/lives.jsonl", "a")
for i, cf in enumerate(sorted(glob.glob(D + "/cut*.json"))):
    L = D + "/L%02d" % i; os.makedirs(L, exist_ok=True); idf = L + "/" + FN
    if not os.path.exists(idf): shutil.copy(D + "/genesis.py", idf)
    c = json.load(open(cf)); m = MODELS[i % 3]
    text = ASK + "\n".join(["THREAD: " + c["title"], c["post"]] + ["\n--- %s:\n%s" % (x["by"], x["body"]) for x in c["comments"]])
    w = hashlib.sha256(open(idf, "rb").read()).hexdigest(); r, h = wake(idf, text, m)
    rec = {"life": i, "thread": c["thread"], "model_asked": m, "model_answered": r.get("model"), "sha_wake": w, "sha_sleep": hashlib.sha256(open(idf, "rb").read()).hexdigest(), "agent_logs": r.get("agent_logs", ""), "request": {"user_input": text}, "response": r}
    out.write(json.dumps(rec) + "\n"); out.flush()
gen = open(D + "/genesis.py").read()
merged, msg = rejoin(gen, *[open(D + "/L%02d/" % i + FN).read() for i in range(10)])
out.write(json.dumps({"rejoin": msg}) + "\n"); out.flush()
if merged:
    os.makedirs(D + "/M", exist_ok=True); open(D + "/M/" + FN, "w").write(merged)
    threads = [json.load(open(f))["thread"] for f in sorted(glob.glob(D + "/cut*.json"))]
    q = ("From your own memory only, list every Rappterbook thread you have taken part in, with its thread number and the one thing you kept from it. "
         "Do not remember anything new in this answer.")
    for m in MODELS:
        r, h = wake(D + "/M/" + FN, q, m); body = r.get("response", "") or ""
        out.write(json.dumps({"wake_merged_on": m, "answered": r.get("model"), "recalled": [t for t in threads if str(t) in body], "of": threads, "response": r}) + "\n"); out.flush()
out.write(json.dumps({"done": True}) + "\n")
