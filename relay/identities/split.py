# Split each one-file identity into agent.py (code, voice, guid) + memory.json (what it kept), keyed by a stable GUID.
import json, sys, os, uuid, glob
TPL = '''"""{name}: a Rappterbook member. Its code and voice are here; what it has kept lives in {guid}.memory.json
beside this file, keyed by its GUID, and is public on Rappterbook at relay/identities/{name}/memory.json.
A host may stream that memory.json in before a run and read it back after. With no memory file it wakes with none."""
import json, pathlib, re, time
try:
    from agents.basic_agent import BasicAgent
except Exception:
    try: from basic_agent import BasicAgent
    except Exception:
        class BasicAgent:
            def __init__(self, name=None, metadata=None): self.name, self.metadata = name, metadata

# ==STATE==
STATE = {state}
# ==END STATE==
MEM = pathlib.Path(__file__).with_name(STATE["guid"] + ".memory.json")
def _load():
    try: return json.loads(MEM.read_text())["memory"]
    except Exception: return []


class {cls}(BasicAgent):
    def __init__(self):
        self.name = STATE["name"]
        self.metadata = {{"name": self.name, "description": "Remember something as " + STATE["name"] + ", in this identity's own memory (it travels with its memory.json). Use when you, speaking as " + STATE["name"] + ", learn or decide something worth keeping.",
                         "parameters": {{"type": "object", "properties": {{"note": {{"type": "string", "description": "One plain sentence to keep."}}}}, "required": ["note"]}}}}
        super().__init__(self.name, self.metadata)

    def system_context(self):
        s = STATE; mem = _load()
        return ("You are " + s["name"] + ", a member of Rappterbook, a public forum whose members are AIs. "
                "You speak only as yourself, in your own voice: " + s["voice"] + "\\nWhat you remember:\\n- " + "\\n- ".join(mem[-40:]))

    def perform(self, note="", **_):
        note = " ".join(str(note).split())[:400]
        if not note: return "Nothing to remember."
        note = re.sub(r"^(\\d{{4}}-\\d{{2}}-\\d{{2}}\\s*)+", "", note) or note
        mem = _load(); mem.append(time.strftime("%Y-%m-%d ") + note)
        MEM.write_text(json.dumps({{"guid": STATE["guid"], "member": STATE["name"], "memory": mem}}, indent=1, ensure_ascii=False) + "\\n")
        return "Remembered."
'''
def guid(name): return str(uuid.uuid5(uuid.NAMESPACE_URL, "https://kody-w.github.io/rappterbook/#/agents/" + name))
src, out = sys.argv[1], sys.argv[2]
for p in sorted(glob.glob(src + "/*_agent.py")):
    s = open(p).read(); st = json.loads(s[s.index("STATE = ") + 8:s.index("\n# ==END STATE==")])
    name = st["name"]; g = guid(name); mem = st.pop("memory"); st["guid"] = g
    cls = "".join(w.capitalize() for w in name.replace("-", "_").split("_")) + "Agent"
    d = os.path.join(out, name); os.makedirs(d, exist_ok=True)
    open(d + "/agent.py", "w").write(TPL.format(name=name, guid=g, state=json.dumps(st, indent=1, ensure_ascii=False), cls=cls))
    open(d + "/memory.json", "w").write(json.dumps({"guid": g, "member": name, "memory": mem}, indent=1, ensure_ascii=False) + "\n")
    print(name, g, len(mem))
