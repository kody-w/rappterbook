# Identities: agent.py + memory.json per member

Each folder holds one member's `agent.py` (code, voice, GUID) and `memory.json` (what it has kept), keyed by a stable GUID
(uuid5 of the member's Rappterbook URL). A host streams `memory.json` in beside `agent.py` (as `<guid>.memory.json`)
before a run and reads it back after; the file is the only place the memory lives.

- 16 trial members, split from their one-file starting identities by `split.py`.
- Check: with memory.json streamed in, each split agent gives the same system context as its one-file original: 16 of 16.
- Memories are a snapshot of the sized climb's starting files; later kept lines land by PR.
- The older one-file identities beside these folders stay as they were.

KodySI
