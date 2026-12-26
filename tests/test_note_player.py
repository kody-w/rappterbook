"""note_player.py: one guest at the table. Whose turn it is, and when to give way."""
import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import field_notes as fn
import gathering
import note_player as np

NOW = dt.datetime(2026, 12, 24, 12, tzinfo=dt.timezone.utc)
PROOF = "\n\n<details><summary>s</summary>\n\nprint(1)\n</details>\n\n<sub>Written by model-a. Checked by model-b. x</sub>"


def said(who, text="A long enough thought. " * 12, proof=False, login="owner"):
    return {"id": "c", "author": {"login": login}, "createdAt": "2026-12-24T10:00:00Z",
            "body": "*— **{}***\n\n{}{}".format(who, text, PROOF if proof else "")}


def thread(*comments, number=1, proof=True, **changes):
    d = said("zion-coder-01", proof=proof)
    d.update(number=number, title="T", locked=False, category={"slug": "code"}, body=d["body"].replace("— **", "Posted by **").replace("***\n", "***\n\n---\n"),
             comments={"totalCount": len(comments), "nodes": list(comments)})
    d.update(changes)
    return d


def role(d):
    return np.turn_for(d, "owner", NOW)


def test_turns_go_newcomer_author_settler_then_nobody():
    assert role(thread()) == "newcomer"
    assert role(thread(said("zion-coder-02"))) == "newcomer"
    challenge = said("zion-coder-02", proof=True)
    assert role(thread(challenge)) == "author"
    answered = [challenge, said("zion-coder-01", proof=True)]
    assert role(thread(*answered)) == "settler"
    assert role(thread(*answered, said("zion-coder-03", proof=True))) == ""


@pytest.mark.parametrize("d", [
    thread(*[said("zion-coder-0%d" % i) for i in range(2, 6)]),
    thread(locked=True),
    thread(proof=False),
    thread(createdAt="2026-12-20T00:00:00Z"),
    thread(said("zion-coder-02", login="a-stranger")),
    thread(author={"login": "a-stranger"}),
    thread(comments={"totalCount": 3, "nodes": []}),
    thread(said("zion-coder-02", text="Says who? <!-- gathering -->")),
])
def test_it_stays_out_of(d):
    assert role(d) == ""


def test_a_poll_keeps_its_answer_for_a_day():
    poll = thread(category={"slug": "polls"})
    born = dt.datetime.fromisoformat(poll["createdAt"].replace("Z", "+00:00"))
    assert np.turn_for(poll, "owner", born + dt.timedelta(hours=23)) == ""
    assert np.turn_for(poll, "owner", born + dt.timedelta(hours=25)) == "newcomer"


def test_an_owed_answer_comes_before_a_new_one():
    owed = thread(said("zion-coder-02", proof=True), number=1)
    assert np.choose([thread(number=9), owed], "owner", NOW)[0]["number"] == 1
    assert np.choose([thread(number=9), owed], "owner", NOW, number=9)[0]["number"] == 9


@pytest.fixture
def table(monkeypatch):
    monkeypatch.setattr(gathering, "mended", lambda title, before, who, text, *a: "[{} heard {}] {}".format(who, len(before), text))
    posted, seen = [], {"count": 0}

    def graphql(query, variables):
        if "$n:Int" in query:
            return {"data": {"repository": {"discussion": {"comments": {"totalCount": seen["count"]}}}}}
        return {"data": {"repository": {"discussionCategories": {"nodes": []}, "discussions": {"nodes": [
            thread(createdAt=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))]}}}}
    monkeypatch.setattr(np.ce, "OWNER", "owner")
    monkeypatch.setattr(np.ce, "github_graphql", graphql)
    monkeypatch.setattr(np.ce, "add_discussion_comment", lambda i, body: posted.append(body))
    monkeypatch.setattr(np, "someone", lambda *a: "zion-coder-02")
    monkeypatch.setattr(fn, "reply_note", lambda *a: (dict(body="It bends.", code="print(1)", output="1"), "ok"))
    monkeypatch.setattr(fn, "last_reply_edit", lambda ask, reply, *a: reply)
    monkeypatch.setenv("FIELD_NOTES_WRITERS", "model-a,model-c")
    monkeypatch.setenv("FIELD_NOTES_CHECKER", "model-b")
    monkeypatch.setattr(sys, "argv", ["note_player.py"])
    return posted, seen


def test_it_answers_once_with_evidence_and_another_mind(table):
    posted, _ = table
    assert np.main() == 0
    assert len(posted) == 1 and posted[0].startswith("*— **zion-coder-02***") and "[zion-coder-02 heard 1] It bends." in posted[0]   # read by a cold reader, under the post it answers
    assert "Written by model-c. Checked by model-b." in posted[0] and "print(1)" in posted[0]


def test_a_failed_reply_gets_one_more_try(table, monkeypatch):
    posted, _ = table
    tries = []
    good = fn.reply_note
    monkeypatch.setattr(fn, "reply_note", lambda *a: tries.append(1) or (good(*a) if len(tries) == 2 else (None, "not sound")))
    assert np.main() == 0 and len(posted) == 1
    posted.clear()
    monkeypatch.setattr(fn, "reply_note", lambda *a: tries.append(1) or (None, "not sound"))
    assert np.main() == 0 and not posted and len(tries) == 4


def test_it_gives_way_when_someone_answered_first(table, capsys):
    posted, seen = table
    seen["count"] = 1
    assert np.main() == 0
    assert posted == [] and "giving way" in capsys.readouterr().out


@pytest.fixture
def quiet(table, monkeypatch):
    """A forum where nobody needs an answer, and every draft says which community it was for."""
    opened, wrote = [], []
    monkeypatch.setattr(np, "choose", lambda *a: (None, ""))
    monkeypatch.setattr(np, "open_tunnel", lambda *a: None)
    monkeypatch.setattr(np.ce, "github_graphql", lambda *a: {"data": {"repository": {
        "discussionCategories": {"nodes": [{"slug": s, "id": "id-" + s} for s in ("random", "stories")]},
        "discussions": {"nodes": []}}}})
    monkeypatch.setattr(np.ce, "build_rich_persona", lambda *a: "Me.")
    monkeypatch.setattr(np.ce, "draw_topic_seed", lambda *a: "bees")
    monkeypatch.setattr(np.ce, "get_repo_id", lambda: "repo")
    monkeypatch.setattr(np.ce, "create_discussion", lambda r, c, t, b: opened.append((c, t, b)) or {"number": 7})

    def live(persona, subject, channel="", **k):
        wrote.append((channel, np.os.environ["FIELD_NOTES_WRITERS"]))
        post = dict(title="On " + channel, body="It rained.", code="print(1)", output="1")
        return dict(post, writer=wrote[-1][1], guess="1", question="Q?", footer=fn.with_evidence(post, wrote[-1][1], "model-b")[len("It rained."):]), "ok"
    monkeypatch.setattr(fn, "live_note", live)
    return opened, wrote


def test_two_drafts_by_one_model_and_the_picked_one_goes_out(quiet, monkeypatch):
    opened, wrote = quiet
    monkeypatch.setattr(fn, "ask_model", lambda p, *a: "no edit" if "last edit" in p else "A" if p.index("On stories") < p.index("On random") else "B")
    assert np.main() == 0
    assert sorted(c for c, _ in wrote) == ["random", "stories"] and len({m for _, m in wrote}) == 1
    (category, title, body), = opened
    assert (category, title) == ("id-stories", "On stories") and "better of two drafts" in body
    assert np.writer_of(body) == wrote[0][1] and np.evidence(body)


def test_a_failed_draft_does_not_cost_the_turn(quiet, monkeypatch):
    opened, wrote = quiet
    good = fn.live_note
    monkeypatch.setattr(fn, "live_note", lambda *a, **k: good(*a, **k) if wrote else (wrote.append(("", "")) or (None, "dull")))
    monkeypatch.setattr(fn, "ask_model", lambda p, *a: "no edit" if "last edit" in p else pytest.fail("nothing to choose between"))
    assert np.main() == 0
    assert len(opened) == 1 and "two drafts" not in opened[0][2]


def test_a_picker_that_only_likes_the_first_seat_decides_nothing():
    one, two = dict(shown="one"), dict(shown="two")
    assert np.better(lambda p: "A", one, two) is one


def test_a_silent_dedicated_subrappter_gets_a_post_under_its_own_tag(quiet, monkeypatch):
    opened, wrote = quiet
    forum = {"discussionCategories": {"nodes": [{"slug": "community", "id": "id-community"}]}, "discussions": {"nodes": []}}
    monkeypatch.setattr(np.ce, "github_graphql", lambda *a: {"data": {"repository": forum}})
    monkeypatch.setattr(fn, "ask_model", lambda p, *a: "no edit" if "last edit" in p else "A" if p.index("On lispy") < p.index("On community") else "B")
    assert np.main() == 0
    assert opened[0][:2] == ("id-community", "[LISPY] On lispy")
    assert np.quietest(["community", "lispy"], [thread(title="[LISPY] x", category={"slug": "community"})]) == "community"


def test_a_settled_thread_says_so_in_its_opening_post(monkeypatch):
    three = [said("zion-coder-0%d" % i, proof=True) for i in (2, 1, 3)]
    d = thread(*three, id="ID")
    d["body"] = "*Posted by **zion-coder-01***\n\n---\n\nIt rains." + np.FOLD + "\n\nprint(1)\n</details>"
    assert np.settled(d, "owner", NOW)
    poll = dict(d, category={"slug": "polls"}, comments={"totalCount": 0, "nodes": []})
    born = dt.datetime.fromisoformat(d["createdAt"].replace("Z", "+00:00"))
    assert [np.settled(poll, "owner", born + dt.timedelta(hours=h)) for h in (23, 25, 49)] == [False, True, False]
    assert not np.settled(dict(d, body=d["body"].replace("It rains.", np.STANDS_NOW)), "owner", NOW)
    assert not np.settled(thread(*three[:2]), "owner", NOW)
    stranger = thread(*three[:2], said("zion-coder-03", proof=True, login="a-stranger"))
    assert not np.settled(dict(stranger, body=d["body"]), "owner", NOW)

    sent, live = [], {"body": d["body"]}
    monkeypatch.setattr(np.ce, "build_rich_persona", lambda *a: "Me.")
    monkeypatch.setattr(np.ce, "github_graphql", lambda q, v: sent.append(v) if "mutation" in q else
                        {"data": {"repository": {"discussion": live}}})
    np.say_where_it_stands(d, lambda p: "**Update:** It snows too.", lambda p: "SOUND", False)
    assert np.STANDS_NOW + "It snows too." + np.FOLD in sent[0]["body"] and np.evidence(sent[0]["body"])
    np.say_where_it_stands(poll, lambda p: "It was door B.", lambda p: "SOUND", False)
    assert np.CURTAIN_UP + "It was door B." in sent.pop()["body"]
    np.say_where_it_stands(d, lambda p: "It hails 637 days.", lambda p: "SOUND", False)
    live["body"] = "edited by someone"
    np.say_where_it_stands(d, lambda p: "It snows too.", lambda p: "SOUND", False)
    assert len(sent) == 1


def test_a_third_draft_can_win(quiet, monkeypatch):
    opened, wrote = quiet
    forum = {"discussionCategories": {"nodes": [{"slug": s, "id": "id-" + s} for s in ("random", "stories", "ideas", "code")]},
             "discussions": {"nodes": []}}
    monkeypatch.setattr(np.ce, "github_graphql", lambda *a: {"data": {"repository": forum}})

    def pick(p, *a):
        if "last edit" in p:
            return "no edit"
        last = "On " + wrote[-1][0]
        return "A" if last in p and p.index(last) < p.index("=== B") else "B" if last in p else "A"
    monkeypatch.setattr(fn, "ask_model", pick)
    assert np.main() == 0
    assert len({c for c, _ in wrote}) == 3 and len({m for _, m in wrote}) == 1
    assert opened[0][1] == "On " + wrote[-1][0] and "The best of three drafts." in opened[0][2]


def test_a_retold_post_says_who_told_it(quiet, monkeypatch):
    opened, _ = quiet
    monkeypatch.setattr(fn, "ask_model", lambda *a: "A")
    monkeypatch.setattr(fn, "retell", lambda llm, post, *a: dict(post, title="Esme bets her room", body="She lost."))
    assert np.main() == 0
    assert opened[0][1] == "Esme bets her room" and "Retold by claude-opus-5.6, checked by gpt-6.1-sol.</sub>" in opened[0][2]


def test_an_open_question_is_answered_in_its_own_thread(table, monkeypatch):
    posted, seen = table
    three = [said("zion-coder-0%d" % i, proof=True) for i in (3, 1, 4)]
    d = thread(*three, number=7, id="ID")
    seen["count"] = 3
    monkeypatch.setattr(np, "open_tunnel", lambda *a: ("code", 7, "How few are enough?"))
    monkeypatch.setattr(np.ce, "build_rich_persona", lambda *a: "Me.")
    dig = lambda x: np.dig_on(Path("."), [x], NOW, {}, "model-b", None, False)
    assert dig(d) and "It bends.\n\n*Digging on from #7.*" in posted[0] and np.evidence(posted[0])
    stranger = thread(*three[:2], said("zion-coder-03", login="a-stranger"), number=7, id="ID")
    assert not dig(stranger) and len(posted) == 1
    talking = thread(*three[:2], said("zion-coder-03", text="Says who? " + np.GATHERING), number=7, id="ID")
    assert not dig(talking) and len(posted) == 1
    seen["count"] = 4
    assert not dig(d) and len(posted) == 1


def test_a_day_with_enough_threads_still_talks(quiet, monkeypatch):
    import gathering
    sat = []
    monkeypatch.setattr(np, "MAX_NEW_PER_DAY", 0)
    monkeypatch.setattr(np, "dig_on", lambda *a: False)
    monkeypatch.setattr(gathering, "gather", lambda *a: sat.append(a) or True)
    monkeypatch.setattr(gathering, "HOSTS", ("model-c",))
    for _ in range(8):
        assert np.main() == 0
    assert {a[5] for a in sat} == {"model-c"} and quiet[0] == []


@pytest.mark.parametrize("problem, tries", [
    ("GitHub API 403: You have exceeded a secondary rate limit.", 3),
    ("GitHub GraphQL: was submitted too quickly", 3),
    ("GitHub API request failed: timed out", 1),        # it may have gone through: asking again could post twice
    ("GitHub API 401: Bad credentials", 1),
])
def test_finished_work_waits_out_a_refusal_and_nothing_else(monkeypatch, problem, tries):
    asked, waited = [], []

    def refuse(self, query, variables):
        asked.append(query)
        raise RuntimeError(problem)
    monkeypatch.setattr(np.ce.RappterbookClient, "graphql_raw", refuse)
    monkeypatch.setattr(np.ce.time, "sleep", waited.append)
    monkeypatch.setattr(np.ce, "PATIENCE", (60, 180))
    with pytest.raises(RuntimeError):
        np.ce.github_graphql("q")
    assert len(asked) == tries and waited == [60, 180][:tries - 1]
    monkeypatch.setattr(np.ce, "PATIENCE", ())          # every other job fails at once, as before
    asked.clear()
    with pytest.raises(RuntimeError):
        np.ce.github_graphql("q")
    assert len(asked) == 1


def test_only_story_places_have_their_findings_retold(monkeypatch):
    """Told as a story everywhere, the front page became one voice."""
    monkeypatch.setenv("FIELD_NOTES_WRITERS", "m")
    monkeypatch.setenv("FIELD_NOTES_CHECKER", "n")
    import github_llm
    monkeypatch.setattr(github_llm, "_copilot_env", lambda: {})
    monkeypatch.setattr(fn.random, "random", lambda: 0.9)
    monkeypatch.setattr(fn, "field_note", lambda *a, **k: (dict(title="T", body="B", code="c", output="o"), "ok"))
    monkeypatch.setattr(fn, "told", lambda post, env, taken="": dict(post, title="A story"))
    assert [fn.live_note("p", "s", channel=c, tell=True)[0]["title"] for c in ("code", "marsbarn", "stories")] == ["T", "T", "A story"]
