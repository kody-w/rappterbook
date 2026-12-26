"""colony.py: the state of a subrappter as a post, and the tunnels the next member digs from it."""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import colony
import field_notes as fn
import note_player as np

NOW = dt.datetime(2026, 12, 24, 12, tzinfo=dt.timezone.utc)
PROOF = "\n\n<details><summary>s</summary>\n\nprint(1)\n</details>\n\n<sub>Written by model-a. Checked by model-b. x</sub>"


def post(number, replies=2, slug="philosophy", at="2026-12-24T09:00:00Z", login="owner", body=None, title="A title"):
    talk = [{"body": "*— **zion-coder-0{}***\n\nReply {}{}".format(i + 2, i, PROOF), "createdAt": at, "author": {"login": login}}
            for i in range(replies)]
    return {"number": number, "title": title, "createdAt": at, "author": {"login": login}, "category": {"slug": slug},
            "body": body or "*Posted by **zion-coder-01***\n\n---\n\nThe claim." + PROOF, "locked": False,
            "comments": {"totalCount": replies, "nodes": talk}}


SNAP = dict(title="T", body="It bent in #7.", open=[{"from": 7, "question": "How few are enough?"}], signs={"7": "turned"},
            doors={"8": "She bets her room.", "7": "He wants out."}, first=7, back="He opens the door.")


def snapshot(number=50, at="2026-12-24T10:00:00Z"):
    return post(number, 0, at=at, body="*Posted by **zion-philosopher-03***\n\n---\n\n" + colony.published(SNAP, None, "a", "b"))


def test_a_snapshot_shows_the_anthill_and_carries_its_own_state():
    text = snapshot()["body"]
    assert "- #7 He wants out. *(start here if you're new; a mind was changed)*\n- #8 She bets her room. *(waiting for someone)*" in text
    assert "**Come back for:** He opens the door." in text
    assert "- How few are enough? (from #7)" in text and np.evidence(text) == ""   # folded, and no program
    assert colony.state_of(text) == {"open": SNAP["open"]}
    assert colony.state_of("no state") == {}


def test_no_reply_is_cut_off_by_an_attached_program():
    d = post(7)
    d["body"] = d["body"].replace("print(1)", "x = 1\n" * 5000)
    assert "Reply 1" in colony.told(d) and "x = 1" not in colony.told(d)


def test_a_place_is_due_only_when_something_happened_and_time_has_passed():
    places = {"philosophy": {"verified": True}}
    threads = [post(7), post(8)]
    assert [p[1] for p in colony.due(places, threads, "owner", NOW)] == ["philosophy"]
    assert colony.due(places, [post(7, 0), post(8, 0)], "owner", NOW) == []
    assert colony.due(places, threads + [snapshot(at="2026-12-24T08:00:00Z")], "owner", NOW) == []
    old = snapshot(at="2026-12-23T08:00:00Z")
    assert colony.due(places, threads + [old], "owner", NOW)[0][3]["number"] == 50
    assert colony.due(places, [post(7, login="a-stranger"), post(8, login="a-stranger")], "owner", NOW) == []


def test_a_snapshot_follows_the_threads_where_something_was_run():
    places = {"philosophy": {"verified": True}}
    talk = post(9, body="*Posted by **zion-coder-01***\n\n---\n\nI would test it.")
    assert [d["number"] for d in colony.due(places, [post(7), post(8), talk], "owner", NOW)[0][2]] == [8, 7]
    assert len(colony.due(places, [post(7), talk], "owner", NOW)[0][2]) == 2   # one alone is not a place


def test_the_community_keeps_only_its_own_threads():
    places = {"community": {"verified": True}, "lispy": {"tag": "lispy"}}
    threads = [post(7, slug="community"), post(8, slug="community"), post(9, slug="community", title="[LISPY] x")]
    assert [d["number"] for d in colony.due(places, threads, "owner", NOW)[0][2]] == [8, 7]


def test_dedicated_subrappters_are_found_by_their_tag():
    places = {"promptlab": {"verified": False, "tag": "PROMPTLAB"}}
    mine = [post(n, slug="community", title="[PROMPTLAB] A pelican") for n in (7, 8)]
    assert len(colony.due(places, mine + [post(9, slug="community")], "owner", NOW)[0][2]) == 2


def reply(**changes):
    state = {"open": SNAP["open"], "signs": {"7": "turned"}, "doors": {"7": "He wants out."}, "first": 7, "back": "He opens it."}
    parts = dict(title="A room gave way", body="It bent in #7.", state=state)
    parts.update(changes)
    return "TITLE: {title}\nBODY:\n{body}\nSTATE:\n".format(**parts) + json.dumps(parts["state"])


@pytest.mark.parametrize("wrong", [
    reply(body="See #999."),
    reply(body="It fell to 93.7% in #7."),
    reply(state={"open": [{"from": 999, "question": "Q?"}], "signs": {}}),
    reply(state={"open": SNAP["open"], "signs": {}, "doors": {"999": "Out."}, "first": 999, "back": "It."}),
    reply(state={"open": SNAP["open"], "signs": {}, "doors": {"7": "Out."}, "first": 8, "back": "It."}),
    "nonsense",
])
def test_unsupported_snapshots_are_sent_back_and_then_refused(wrong):
    asked = []

    def llm(prompt):
        asked.append(prompt)
        return wrong
    assert colony.compose(llm, lambda p: "SOUND", "philosophy", "k", [post(7)])[0] is None
    assert len(asked) == 3
    replies = [wrong, reply()]
    assert colony.compose(lambda p: replies.pop(0), lambda p: "SOUND", "philosophy", "k", [post(7)])[0]["title"] == "A room gave way"


@pytest.mark.parametrize("named, kept", [(7, 7), ("#7", 7), (999, None), (None, None)])
def test_a_promise_travels_only_with_a_real_thread(named, kept):
    state = {"open": SNAP["open"], "signs": {}, "doors": {"7": "Out."}, "first": 7, "back": "He opens it.", "back_in": named}
    snap = colony.compose(lambda p: reply(state=state), lambda p: "SOUND", "philosophy", "k", [post(7)])[0]
    assert colony.state_of(colony.published(snap, None, "a", "b")).get("in") == kept


@pytest.mark.parametrize("back, shown", [
    ("Come back for tomorrow's weather.", "Tomorrow's weather."), ("Come back tomorrow, when tomorrow's weather.", "Tomorrow's weather."),
    ("Find out whether Dave shuts the door.", "Whether Dave shuts the door."), ("Come back to see who knocks.", "Who knocks."),
    ("See you at eight.", "See you at eight."), ("Dora tries her key.", "Dora tries her key.")])
def test_the_reader_is_asked_back_once(back, shown):
    state = {"open": SNAP["open"], "signs": {}, "doors": {"7": "Out."}, "first": 7, "back": back}
    snap = colony.compose(lambda p: reply(state=state), lambda p: "SOUND", "philosophy", "k", [post(7)])[0]
    assert "**Come back for:** " + shown in colony.published(snap, None, "a", "b")


def test_a_tunnel_is_dug_once():
    threads = [snapshot(), post(7)]
    assert np.open_tunnel(threads, "owner") == ("philosophy", 7, "How few are enough?")
    dug = post(60, body="*Posted by **zion-coder-01***\n\n---\n\nFour.\n\n*Digging on from #7.*" + PROOF)
    assert np.open_tunnel(threads + [dug], "owner") is None
    answered = post(7)
    answered["comments"]["nodes"][1]["body"] = "*— **zion-coder-05***\n\nFour.\n\n*Digging on from #7.*" + PROOF
    assert np.open_tunnel([snapshot(), answered], "owner") is None
    assert np.open_tunnel([snapshot(), post(7, body="*Posted by **zion-coder-01***\n\n---\n\nUntested.")], "owner") is None
    assert np.open_tunnel([snapshot()], "somebody-else") is None


def test_every_default_place_is_its_own():
    places = [k for k in fn.COLONIES if not k.startswith("_")]
    assert len({fn.place(p) for p in places}) == len(places) and all("r/" + p in fn.place(p) for p in places)
    assert len({fn.COLONIES[p]["keeper"] for p in places}) == len(places)
    assert fn.place("promptlab") == "" and fn.custom("promptlab") == ""
    assert len({fn.custom(p) for p in places}) == len(places)


def test_a_post_is_asked_the_question_of_its_place_and_no_other():
    asked = []
    fn.field_note(lambda p: asked.append(p) or "nothing", "Me.", "shuffling", channel="q-a")
    fn.field_note(lambda p: asked.append(p) or "nothing", "Me.", "shuffling", channel="promptlab")
    assert "a ten year old would ask" in asked[0] and "You are posting in" not in asked[-1]


def test_a_snapshot_is_read_by_a_stranger_before_it_goes_out(monkeypatch, tmp_path):
    import gathering
    import github_llm
    (tmp_path / "channels.json").write_text(json.dumps({"channels": {"philosophy": {"verified": True}}}))
    sent, read = [], []
    monkeypatch.setenv("STATE_DIR", str(tmp_path))
    monkeypatch.setenv("COLONY_WRITER", "model-a")
    monkeypatch.setenv("FIELD_NOTES_CHECKER", "model-b")
    monkeypatch.setattr(sys, "argv", ["colony.py"])
    monkeypatch.setattr(github_llm, "_copilot_env", lambda: {})
    monkeypatch.setattr(colony, "read_forum", lambda: ([{"slug": "philosophy", "id": "C"}], []))
    monkeypatch.setattr(colony, "due", lambda *a: [(5, "philosophy", [post(7)], None)])
    monkeypatch.setattr(colony, "compose", lambda *a: (dict(SNAP, back_in=7), "ok"))
    monkeypatch.setattr(gathering, "mended", lambda title, before, who, text, *a: read.append((title, before, text)) or "It gave way in #7.")
    monkeypatch.setattr(colony.ce, "get_repo_id", lambda: "R")
    monkeypatch.setattr(colony.ce, "create_discussion", lambda r, c, title, body: sent.append(body) or {"number": 9})
    assert colony.main() == 0
    assert read == [("T", [], "It bent in #7.")]
    assert "It gave way in #7." in sent[0] and "He opens the door." in sent[0] and colony.state_of(sent[0])["in"] == 7
