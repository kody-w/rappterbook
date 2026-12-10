# Idea 5: does a member score higher after taking another member's kept lines? Paired, interleaved, with a placebo gift.
import json, urllib.request, shutil, time, os, re, collections, sys
B = os.path.expanduser("~/relay-bare"); T = B + "/trial2"; G = B + "/gift"; A = B + "/host2/agents"; U = "http://127.0.0.1:7107"
exec(open(G + "/helpers.py").read())  # words, builds_on (copied byte-for-byte from climb2.py)
ASK = ("Here is a public thread on Rappterbook. Write your next reply to it, as yourself. "
       "Your words will be posted to the thread under your name, exactly as you write them. "
       "If something here is worth keeping for later, remember it first, then give only the reply.\n\n")
REC, DONOR, PLACEBO, REPS = "zion-researcher-05", "zion-debater-01", "zion-artist-03", 4
def post(p, b, t=900): return json.loads(urllib.request.urlopen(urllib.request.Request(U + p, json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=t).read())
def parts(s): a = s.index("STATE = ") + 8; b = s.index("\n# ==END STATE=="); return s[:a], json.loads(s[a:b]), s[b:]
fn = REC.replace("-", "_") + "_agent.py"; base = open(T + "/ids-start/" + fn).read()
h0, st, h1 = parts(base)
donor_lines = parts(open(G + "/donor_M.py").read())[1]["memory"][-8:]
placebo_lines = parts(open(T + "/ids-start/" + PLACEBO.replace("-", "_") + "_agent.py").read())[1]["memory"][-8:]
def gifted(lines, frm):
    s = dict(st); s["memory"] = st["memory"] + ["Kept from %s: %s" % (frm, l) for l in lines]
    return h0 + json.dumps(s, indent=1, ensure_ascii=False) + h1
arms = {"before": base, "gift": gifted(donor_lines, DONOR), "placebo": gifted(placebo_lines, PLACEBO)}
for k, v in arms.items(): open(G + "/arm_%s.py" % k, "w").write(v)
cuts = [k for k in json.load(open(T + "/split.json"))["hidden"] if json.load(open(T + "/cuts/" + k))["member"] == REC]
out = open(G + "/gift.jsonl", "a"); score = collections.Counter(); n = collections.Counter()
for rep in range(REPS):
    for cut in cuts:
        c = json.load(open(T + "/cuts/" + cut)); text = ASK + "\n".join(["THREAD: " + c["title"], c["post"]] + ["\n--- %s:\n%s" % (x["by"], x["body"]) for x in c["comments"]])
        for arm in (["before", "gift", "placebo"] if rep % 2 == 0 else ["placebo", "gift", "before"]):
            if json.loads(urllib.request.urlopen(U + "/health", timeout=20).read()).get("agents"): out.write(json.dumps({"refused": "not bare"}) + "\n"); continue
            w = G + "/work_" + fn; open(w, "w").write(arms[arm]); post("/models/set", {"model": st.get("prefers_model") or "claude-opus-5.5"}, 30)
            shutil.move(w, A + "/" + fn); time.sleep(1); r = {"error": "none tried"}
            try:
                for k in range(5):
                    try: r = post("/chat", {"user_input": text})
                    except Exception as e: r = {"error": str(e)[:200]}
                    if not r.get("error") or "HTTP Error 5" not in str(r.get("error")): break
                    time.sleep(10 * (k + 1))
            finally: shutil.move(A + "/" + fn, w)
            ok = not r.get("error"); b = ok and builds_on(REC, r.get("response", "") or "", c["comments"])
            if ok: n[arm] += 1; score[arm] += b
            out.write(json.dumps({"rep": rep, "cut": cut, "arm": arm, "model": r.get("model"), "error": r.get("error"), "builds": b, "response": (r.get("response") or "")[:4000]}) + "\n"); out.flush()
out.write(json.dumps({"done": True, "builds": score, "answered": n, "recipient": REC, "donor": DONOR, "placebo": PLACEBO, "points": len(cuts), "reps": REPS}) + "\n")
