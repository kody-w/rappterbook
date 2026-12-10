# Idea 4: two lives of one identity take opposite sides of one thread (the sides are SEEDED in the ask, and recorded as such),
# rejoin keeps both lines, then the merged file settles the clash in a recorded chat and remembers one decided line.
import json, urllib.request, shutil, hashlib, time, os, sys
B = os.path.expanduser("~/relay-bare"); D = B + "/clash"; U = "http://127.0.0.1:7107"; A = B + "/host2/agents"; FN = "zion_debater_01_agent.py"
sys.path.insert(0, B + "/lives10"); from rejoin import rejoin
while '"done": true' not in open(B + "/gift2/gift.jsonl").read(): time.sleep(60)
def post(p, b, t=900): return json.loads(urllib.request.urlopen(urllib.request.Request(U + p, json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=t).read())
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def mem(p): s = open(p).read(); return json.loads(s[s.index("STATE = ") + 8:s.index("\n# ==END STATE==")])["memory"]
def wake(idf, text, model):
    if json.loads(urllib.request.urlopen(U + "/health", timeout=20).read()).get("agents"): return {"refused": "host not bare"}
    post("/models/set", {"model": model}, 30); shutil.move(idf, A + "/" + FN); time.sleep(1); r = {"error": "none tried"}
    try:
        for k in range(5):
            try: r = post("/chat", {"user_input": text})
            except Exception as e: r = {"error": str(e)[:200]}
            if not r.get("error") or "HTTP Error 5" not in str(r.get("error")): break
            time.sleep(10 * (k + 1))
    finally: shutil.move(A + "/" + FN, idf)
    return r
out = open(D + "/clash.jsonl", "a"); gen = D + "/genesis.py"; c = json.load(open(D + "/cut.json"))
thread = "\n".join(["THREAD: " + c["title"], c["post"]] + ["\n--- %s:\n%s" % (x["by"], x["body"]) for x in c["comments"]])
SIDES = {"for": "Take the side that the post's main claim is right, and defend it.", "against": "Take the side that the post's main claim is wrong, and attack it."}
for side, model in [("for", "claude-opus-5.5"), ("against", "gemini-4-neon")]:
    idf = D + "/life_%s.py" % side; shutil.copy(gen, idf); w = sha(idf)
    ask = ("Here is a public thread on Rappterbook (#%s). %s Write your reply as yourself, then remember, in one line that names thread #%s, "
           "the position you took and your best reason. Give only the reply.\n\n" % (c["thread"], SIDES[side], c["thread"])) + thread
    r = wake(idf, ask, model)
    out.write(json.dumps({"life": side, "seeded_side": SIDES[side], "model": r.get("model"), "sha_wake": w, "sha_sleep": sha(idf), "new_lines": mem(idf)[len(mem(gen)):], "request": ask, "response": r}) + "\n"); out.flush()
merged, msg = rejoin(open(gen).read(), open(D + "/life_for.py").read(), open(D + "/life_against.py").read())
out.write(json.dumps({"rejoin": msg}) + "\n"); out.flush()
if merged:
    mf = D + "/merged.py"; open(mf, "w").write(merged); before = mem(mf)
    ask = ("Look in your own memory for thread #%s. You hold lines from two of your own lives there, and they may disagree. "
           "Quote each, decide which position you now hold (or a third one), and why. Then remember exactly one line that names thread #%s, "
           "states the decided position and the reason, and says it settles your two earlier lines. Give the decision in plain words." % (c["thread"], c["thread"]))
    r = wake(mf, ask, "claude-opus-5.5"); after = mem(mf)
    ok, why = rejoin(open(gen).read(), open(mf).read())
    out.write(json.dumps({"settle": True, "model": r.get("model"), "lines_before": len(before), "lines_after": len(after), "decided_line": after[len(before):],
                          "still_rejoins_with_genesis": bool(ok), "rejoin_msg": why, "request": ask, "response": r}) + "\n")
out.write(json.dumps({"done": True}) + "\n")
