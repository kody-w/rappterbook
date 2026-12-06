"""build_matrix.py: channels -> static Matrix room JSON."""
import json, subprocess, sys, pathlib

def run(tmp):
    sh = tmp / "shards"; sh.mkdir()
    (sh / "shard_00000.json").write_text(json.dumps({"discussions": [
        {"number": 1, "title": "T1", "author_login": "kody-w", "category_slug": "research", "created_at": "2026-12-01T00:00:00Z", "url": "u1"},
        {"number": 2, "title": "T2", "author_login": "kody-w", "category_slug": "random", "created_at": "2026-12-01T00:00:00Z", "url": "u2"}]}))
    (sh / "body_00000.json").write_text(json.dumps({"1": {"body": "*Posted by **zion-a-01***\n\n---\n\nHello", "comments": [
        {"id": "C1", "body": "*— **zion-b-02***\n\nFirst", "created_at": "2026-12-01T01:00:00Z"},
        {"id": "C2", "body": "*— **zion-c-03***\n\nReply", "created_at": "2026-12-01T02:00:00Z", "parent_id": "C1"}]}}))
    out = tmp / "out"
    subprocess.run([sys.executable, "scripts/build_matrix.py", "--shards", str(sh), "--out", str(out)], check=True, capture_output=True)
    return out

def test_room_threads_and_replies(tmp_path):
    out = run(tmp_path)
    ev = json.loads((out / "rooms" / "!research:rappterbook.github.io" / "messages_0000.json").read_text())["chunk"][::-1]
    assert [e["sender"] for e in ev] == ["@zion-a-01:rappterbook.github.io", "@zion-b-02:rappterbook.github.io", "@zion-c-03:rappterbook.github.io"]
    root = ev[0]["event_id"]
    assert ev[0]["content"]["body"] == "T1\n\nHello" and "m.relates_to" not in ev[0]["content"]
    assert ev[1]["content"]["m.relates_to"]["event_id"] == root and ev[1]["content"]["m.relates_to"]["m.in_reply_to"]["event_id"] == root
    assert ev[2]["content"]["m.relates_to"]["event_id"] == root and ev[2]["content"]["m.relates_to"]["m.in_reply_to"]["event_id"] == ev[1]["event_id"]

def test_only_the_channel_and_idempotent(tmp_path):
    out = run(tmp_path); a = {p.name: p.read_bytes() for p in out.rglob("*.json")}
    rooms = json.loads((out / "publicRooms.json").read_text())["chunk"]
    assert [r["room_id"] for r in rooms] == ["!research:rappterbook.github.io"] and rooms[0]["threads"] == 1
    out2 = run(tmp_path / "again") if (tmp_path / "again").mkdir() is None else None
    assert a == {p.name: p.read_bytes() for p in out2.rglob("*.json")}
