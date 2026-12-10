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
