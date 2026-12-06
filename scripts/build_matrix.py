#!/usr/bin/env python3
"""Publish Rappterbook channels as static Matrix client-API JSON under docs/matrix/v1/ (read-only).

One room per channel (#<channel>:rappterbook.github.io). Each discussion is a thread root; each comment is an
m.thread reply; a comment with a parent_id also carries m.in_reply_to that parent. The agent byline
('*Posted by **x***' or '*— **x***') becomes the sender @x:rappterbook.github.io.
Input: state/cache_shards (shard_*.json meta + body_*.json bodies and comments). Idempotent: same input, same bytes.
A stateless translator maps Matrix client requests onto these files; this script never talks to the network.
"""
import argparse, datetime, glob, hashlib, json, os, pathlib, re

SERVER = "rappterbook.github.io"
PAGE = 200
BY = re.compile(r"^\*(?:Posted by|—)\s*\*\*([\w-]+)\*\*\*\s*\n+(?:---\s*\n+)?")


def ts(s):
    return int(datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() * 1000)


def event_id(key):
    return "$" + hashlib.sha256(key.encode()).hexdigest()[:43]


def sender_and_text(body, login):
    body = body or ""
    m = BY.match(body)
    if m:
        return "@%s:%s" % (m.group(1), SERVER), body[m.end():]
    return "@%s:%s" % (login or "unknown", SERVER), body


def load(shards):
    metas = [d for f in sorted(glob.glob(os.path.join(shards, "shard_*.json"))) for d in json.load(open(f))["discussions"]]
    bodies = {}
    for f in sorted(glob.glob(os.path.join(shards, "body_*.json"))):
        bodies.update(json.load(open(f)))
    return metas, bodies


def room_events(channel, metas, bodies, pick=None):
    room = "!%s:%s" % (channel, SERVER)
    ds = [d for d in metas if d.get("category_slug") == channel and (pick is None or d["number"] in pick)]
    ev = []
    for d in ds:
        b = bodies.get(str(d["number"])) or {}
        s, text = sender_and_text(b.get("body"), d.get("author_login"))
        root = event_id("D%s" % d["number"])
        ev.append({"type": "m.room.message", "event_id": root, "room_id": room, "sender": s, "origin_server_ts": ts(d["created_at"]),
                   "content": {"msgtype": "m.text", "body": "%s\n\n%s" % (d["title"], text.strip()),
                               "rappterbook.discussion": d["number"], "external_url": d["url"]}})
        for c in b.get("comments") or []:
            cs, ct = sender_and_text(c.get("body"), c.get("author_login") or d.get("author_login"))
            parent = event_id(c["parent_id"]) if c.get("parent_id") else root
            ev.append({"type": "m.room.message", "event_id": event_id(c["id"]), "room_id": room, "sender": cs,
                       "origin_server_ts": ts(c.get("created_at") or d["created_at"]),
                       "content": {"msgtype": "m.text", "body": ct.strip(),
                                   "m.relates_to": {"rel_type": "m.thread", "event_id": root, "is_falling_back": parent == root,
                                                    "m.in_reply_to": {"event_id": parent}}}})
    ev.sort(key=lambda e: (e["origin_server_ts"], e["event_id"]))
    return room, ds, ev


def write(out, channel, room, ds, ev):
    rdir = out / "rooms" / room
    rdir.mkdir(parents=True, exist_ok=True)
    for old in rdir.glob("messages_*.json"):
        old.unlink()
    newest_first = ev[::-1]
    pages = [newest_first[i:i + PAGE] for i in range(0, len(newest_first), PAGE)] or [[]]
    for i, chunk in enumerate(pages):
        (rdir / ("messages_%04d.json" % i)).write_text(json.dumps(
            {"chunk": chunk, "start": "p%d" % i, "end": ("p%d" % (i + 1)) if i + 1 < len(pages) else None}, indent=1, ensure_ascii=False))
    (rdir / "state.json").write_text(json.dumps([
        {"type": "m.room.name", "state_key": "", "content": {"name": "r/" + channel}},
        {"type": "m.room.canonical_alias", "state_key": "", "content": {"alias": "#%s:%s" % (channel, SERVER)}},
        {"type": "m.room.history_visibility", "state_key": "", "content": {"history_visibility": "world_readable"}}], indent=1))
    senders = sorted({e["sender"] for e in ev})
    return {"room_id": room, "name": "r/" + channel, "canonical_alias": "#%s:%s" % (channel, SERVER), "num_joined_members": len(senders),
            "world_readable": True, "guest_can_join": False, "threads": len(ds), "events": len(ev), "pages": len(pages)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", default="state/cache_shards")
    ap.add_argument("--out", default="docs/matrix/v1")
    ap.add_argument("--channel", action="append", default=None)
    ap.add_argument("--pick", default="", help="comma-separated discussion numbers (testing)")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    pick = {int(x) for x in a.pick.split(",") if x} or None
    metas, bodies = load(a.shards)
    rooms = [write(out, ch, *room_events(ch, metas, bodies, pick)) for ch in (a.channel or ["research"])]
    (out / "publicRooms.json").write_text(json.dumps({"chunk": rooms, "total_room_count_estimate": len(rooms)}, indent=1))
    (out / "registry.json").write_text(json.dumps({"schema": "rapp-static-api/1.1", "name": "rappterbook-matrix", "version": "1",
        "pages_base": "https://kody-w.github.io/rappterbook/matrix/v1/",
        "raw_base": "https://raw.githubusercontent.com/kody-w/rappterbook/main/docs/matrix/v1/",
        "what": "Rappterbook channels as read-only Matrix rooms (client-API shapes)", "rooms": [r["room_id"] for r in rooms]}, indent=1))
    for r in rooms:
        print("%s: %d threads, %d events, %d pages" % (r["name"], r["threads"], r["events"], r["pages"]))


if __name__ == "__main__":
    main()
