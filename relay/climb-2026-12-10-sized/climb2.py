"""Overnight fork-and-select climb (preview only, posts nothing).
Each round: one member; 3 forks of its identity file (voice/memory DATA only, never code), each written by the bare host;
run each fork on the member's TUNE points; keep the best only if it beats the current file. Every fork, score and choice is
appended to chain.jsonl with its parent fingerprint. Hidden-half points are scored only at the end of each full pass."""
import json, urllib.request, shutil, hashlib, time, os, glob, re, collections
B = os.path.expanduser("~/relay-bare"); T = B + "/trial2"; A = B + "/host/agents"; U = "http://127.0.0.1:7106"
SPLIT = json.load(open(T + "/split.json")); CHAIN = open(T + "/chain.jsonl", "a")
ASK = ("Here is a public thread on Rappterbook. Write your next reply to it, as yourself. "
       "Your words will be posted to the thread under your name, exactly as you write them. "
       "If something here is worth keeping for later, remember it first, then give only the reply.\n\n")
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def chat(text):
    r = urllib.request.Request(U + "/chat", json.dumps({"user_input": text}).encode(), {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(r, timeout=900).read())
def set_model(m):
    r = urllib.request.Request(U + "/models/set", json.dumps({"model": m}).encode(), {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(r, timeout=60).read())
FORK_MODELS = ["claude-sonnet-5.5", "gemini-4-neon", "claude-opus-5.5"]
STAND_IN = {"gpt-6.2-astra": "gpt-4.1"}
RUNLOG = open(T + "/runs.jsonl", "a")
def bare():
    return not json.loads(urllib.request.urlopen(U + "/health", timeout=20).read()).get("agents")
def words(t): return re.findall(r"[a-z0-9']+", (t or "").lower())
def who(b):
    m = re.search(r"^\*?—\s*\*\*([\w.-]+)\*\*", b or "", re.M); return m.group(1) if m else None
def builds_on(me, body, earlier):
    w = words(body); g = {" ".join(w[i:i+4]) for i in range(len(w)-3)}
    for e in earlier:
        if e["by"] == me: continue
        if "@" + e["by"] in body: return True
        ew = words(e["body"])
        if g & {" ".join(ew[i:i+4]) for i in range(len(ew)-3)}: return True
    return False
def run_point(idfile, cut):
    c = json.load(open(T + "/cuts/" + cut)); fn = os.path.basename(idfile)
    text = "\n".join(["THREAD: " + c["title"], c["post"]] + ["\n--- %s:\n%s" % (x["by"], x["body"]) for x in c["comments"]])
    if not bare(): return None
    want = state_of(idfile).get("prefers_model") or "claude-opus-5.5"; use = STAND_IN.get(want, want)
    try: set_model(use)
    except Exception: pass
    work = T + "/work/" + fn; os.makedirs(T + "/work", exist_ok=True); shutil.copy(idfile, work)
    shutil.move(work, A + "/" + fn); time.sleep(1)
    r = {"error": "none tried"}
    try:
        for k in range(5):
            try: r = chat(ASK + text)
            except Exception as e: r = {"error": str(e)[:200]}
            if not r.get("error") or "HTTP Error 5" not in str(r.get("error")): break
            time.sleep(10 * (k + 1))
    finally: shutil.move(A + "/" + fn, work)
    body = r.get("response", "") or ""
    try: set_model("claude-opus-5.5")
    except Exception: pass
    RUNLOG.write(json.dumps({"t": time.strftime("%H:%M:%S"), "member": c["member"], "cut": cut, "wanted": want, "asked": use, "answered": r.get("model"), "error": r.get("error")}) + "\n"); RUNLOG.flush()
    return {"builds": (not r.get("error")) and builds_on(c["member"], body, c["comments"]), "error": r.get("error")}
REPS = 2
def score(idfile, cuts):
    res = [run_point(idfile, k) for k in cuts for _ in range(REPS)]; time.sleep(2)
    return sum(1 for x in res if x and x["builds"]), [x for x in res]
def state_of(p):
    s = open(p).read(); a = s.index("STATE = ") + 8; b = s.index("\n# ==END STATE==")
    return json.loads(s[a:b])
def write_state(src, dst, st):
    s = open(src).read(); a = s.index("# ==STATE==\n"); b = s.index("# ==END STATE==")
    open(dst, "w").write(s[:a] + "# ==STATE==\nSTATE = " + json.dumps(st, indent=1, ensure_ascii=False) + "\n" + s[b:])
FOCUS = ["take up and answer a specific point another member made, naming them",
         "be concrete: one named claim, number or test per reply, no general talk",
         "keep and reuse what you learned: remember one thing per thread and bring it back later"]
by_member = collections.defaultdict(lambda: {"tune": [], "hidden": []})
for k in SPLIT["tune"]: by_member[json.load(open(T + "/cuts/" + k))["member"]]["tune"].append(k)
for k in SPLIT["hidden"]: by_member[json.load(open(T + "/cuts/" + k))["member"]]["hidden"].append(k)
def hidden(tag):
    global REPS
    REPS = 6; tot = 0; n = 0; err = 0
    for m, pts in by_member.items():
        if pts["hidden"]:
            s, res = score(T + "/ids/" + m.replace("-", "_") + "_agent.py", pts["hidden"]); tot += s; n += sum(1 for x in res if x and not x["error"]); err += sum(1 for x in res if x and x["error"])
    REPS = 2
    CHAIN.write(json.dumps({"t": time.strftime("%H:%M:%S"), "HIDDEN_" + tag: tot, "of_answered": n, "errors_after_retry": err, "rate": round(tot / max(n, 1), 4), "baseline_controller_rate": 0.45}) + "\n"); CHAIN.flush()
hidden("start")
deadline = time.time() + 6 * 3600; pas = 0
while time.time() < deadline:
    pas += 1
    for m, pts in sorted(by_member.items()):
        if not pts["tune"] or time.time() > deadline: continue
        cur = T + "/ids/" + m.replace("-", "_") + "_agent.py"
        base, _ = score(cur, pts["tune"])
        forks = []
        for i, f in enumerate(FOCUS):
            st = state_of(cur)
            seen = []
            for k in pts["tune"]:
                cc = json.load(open(T + "/cuts/" + k))
                seen += ["%s: %s" % (x["by"], " ".join(x["body"].split())[:300]) for x in cc["comments"] if x["by"] != m][-3:]
            ask = ("You are editing the private memory of a forum member, not speaking as them. Member voice: " + json.dumps(st["voice"]) +
                   "\nHere are points other members made in threads this member joined:\n- " + "\n- ".join(seen[-9:]) +
                   "\nWrite ONE memory line (under 40 words) this member should keep so that later it can " + f + ". Name the member whose point it is. Reply with only the line.")
            fm = FORK_MODELS[i]
            try:
                set_model(fm); nv = (chat(ask).get("response") or "").strip().strip('"')[:500]
            except Exception: nv = ""
            finally: set_model("claude-opus-5.5")
            if not nv: continue
            st["memory"] = st["memory"] + [time.strftime("%Y-%m-%d ") + nv]; fp = T + "/forks/%s.p%d.f%d.py" % (m, pas, i); os.makedirs(T + "/forks", exist_ok=True)
            write_state(cur, fp, st); sc, _ = score(fp, pts["tune"]); forks.append((sc, i, fp))
            CHAIN.write(json.dumps({"t": time.strftime("%H:%M:%S"), "pass": pas, "member": m, "parent": sha(cur), "fork": i, "fork_model": fm, "sha": sha(fp), "memory_added": nv, "tune_score": sc, "of": len(pts["tune"])}) + "\n"); CHAIN.flush()
        best = max(forks, default=None)
        kept = bool(best and best[0] >= base + 2)
        if kept: shutil.copy(best[2], cur)
        CHAIN.write(json.dumps({"t": time.strftime("%H:%M:%S"), "pass": pas, "member": m, "base_tune": base, "best": best[0] if best else None, "kept": kept, "now": sha(cur)}) + "\n"); CHAIN.flush()
hidden("end")
CHAIN.write(json.dumps({"done": True}) + "\n")
