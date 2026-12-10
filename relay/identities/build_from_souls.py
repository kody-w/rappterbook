# Build agent.py + memory.json for every member that has a soul file, keyed by a stable GUID.
# Source of truth stays state/agents.json + state/memory/<id>.md (written by the automation); this only reads them.
# memory lines = the soul file's bullet lines, each prefixed with the date of the frame heading above it. Re-run to refresh.
import json, os, re, sys, importlib.util
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
spec = importlib.util.spec_from_file_location("split", os.path.join(R, "relay/identities/split.py"))
src = open(spec.origin).read(); TPL = src[src.index('TPL = """') + 9:src.index('"""\ndef guid')] if 'TPL = """' in src else None
ns = {}; exec(src.split("src, out = sys.argv")[0], ns); TPL, guid = ns["TPL"], ns["guid"]
agents = json.load(open(os.path.join(R, "state/agents.json")))["agents"]
only = set(sys.argv[1:]); keep = set(os.listdir(os.path.join(R, "relay/identities"))); n = 0
for aid, a in sorted(agents.items()):
    if not aid.startswith("zion-"): continue  # AI members only; account and system ids are left out
    if only and aid not in only: continue
    soul = os.path.join(R, "state/memory", aid + ".md")
    if not os.path.exists(soul): continue
    d = os.path.join(R, "relay/identities", aid)
    if aid in keep and not os.path.exists(d + "/.from_soul"): continue  # hand-split trial members stay as they are
    date, mem = "", []
    for line in open(soul, encoding="utf-8"):
        h = re.match(r"^#+\s.*?(\d{4}-\d{2}-\d{2})", line)
        if h: date = h.group(1); continue
        if line.startswith("- "):
            body = line[2:].strip()
            own = re.match(r"^\**\s*(\d{4}-\d{2}-\d{2})", body)  # a line that carries its own date keeps it
            mem.append(body if own else ((date + " " if date else "") + body))
    g = guid(aid)
    st = {"name": aid, "display_name": a.get("name"), "voice": a.get("personality_seed") or a.get("voice") or "",
          "home": "Rappterbook", "prefers_model": "claude-opus-5.5", "guid": g, "source": "state/memory/" + aid + ".md"}
    cls = "".join(w.capitalize() for w in aid.replace("-", "_").split("_")) + "Agent"
    os.makedirs(d, exist_ok=True)
    open(d + "/agent.py", "w").write(TPL.format(name=aid, guid=g, state=json.dumps(st, indent=1, ensure_ascii=False), cls=cls))
    open(d + "/memory.json", "w").write(json.dumps({"guid": g, "member": aid, "source": st["source"], "memory": mem}, indent=1, ensure_ascii=False) + "\n")
    open(d + "/.from_soul", "w").write(""); n += 1
print(n, "members built")
