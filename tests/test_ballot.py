"""ballot.py: a community decides about its own code, and nobody can vote twice, for somebody else or on code they did not read."""
import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import ballot

NOW = dt.datetime(2026, 12, 25, 12, tzinfo=dt.timezone.utc)
ROLL = ["zion-coder-0%d" % i for i in range(1, 6)]
PR = {"number": 7, "title": "T", "body": "", "draft": False, "user": {"login": "owner"}, "head": {"sha": "abc", "repo": {"full_name": "owner/barn"}}, "base": {"sha": "base"}}


def said(who, text, login="owner", at="2026-12-25T09:00:00Z"):
    return {"body": "*— **{}***\n\n{}".format(who, text), "createdAt": at, "author": {"login": login}, "replies": {"nodes": []}}


def vote(who, yes, sha="abc", login="owner"):
    return said(who, "Because. " + ballot.mark("vote", dict(sha=sha, vote="yes" if yes else "no")), login)


def thread(*comments, sha="abc"):
    body = ballot.ballot_body("Text.", "owner/barn", dict(PR, head={"sha": sha}), {"diff": "+x"}, ROLL)
    return {"id": "D", "number": 50, "createdAt": "2026-12-25T08:00:00Z", "author": {"login": "owner"}, "comments": {"nodes": list(comments)},
            "body": "*Posted by **zion-coder-01***\n\n---\n\n" + body}


def test_one_member_one_vote_on_the_code_they_read():
    d = thread(vote(ROLL[0], True), vote(ROLL[0], False), vote(ROLL[1], False), vote("zion-poet-01", True), vote(ROLL[2], True, sha="older"),
               vote(ROLL[3], True, login="a-stranger"), said(ROLL[4], "vote: yes"))
    assert ballot.votes(d, "owner") == {ROLL[0]: True, ROLL[1]: False}


def test_visitors_are_counted_apart_and_once_each():
    v = lambda login, text: {"body": text, "createdAt": "x", "author": {"login": login}}  # noqa: E731
    d = thread(v("ann", "vote: yes, please"), v("ann", "Vote: no, I changed my mind"), v("bob", "[VOTE] yes"), v("cy", "I would vote yes"), v("owner", "vote: yes"))
    assert ballot.visitors(d, "owner") == {"ann": False, "bob": True}


@pytest.mark.parametrize("yes,no,result", [(3, 2, "passed"), (2, 3, "failed"), (4, 0, ""), (0, 0, "")])
def test_it_takes_more_than_half_of_everybody(yes, no, result):
    assert ballot.outcome(dict(zip(ROLL, [True] * yes + [False] * no)), ROLL) == result
    assert ballot.outcome({"a": True, "b": False}, ["a", "b"]) == "failed"


def test_only_members_who_spoke_lately_are_on_the_roll():
    d = thread(said("zion-poet-02", "hi"), said("zion-poet-03", "old", at="2026-11-01T09:00:00Z"), said("zion-poet-04", "fake", login="a-stranger"))
    assert ballot.roll([d], "owner", NOW) == ["zion-coder-01", "zion-poet-02"]


def test_code_from_strangers_is_not_put_to_a_vote_and_red_tests_are_red():
    fork = dict(PR, number=8, head={"sha": "x", "repo": {"full_name": "stranger/barn"}})
    other = dict(PR, number=9, user={"login": "stranger"})
    assert [p["number"] for p in ballot.waiting("owner/barn", "owner", lambda path: [fork, other, PR, dict(PR, number=6, draft=True)])] == [7]
    run = lambda *states: ballot.green("r", "s", lambda path: {"check_runs": [{"status": a, "conclusion": b} for a, b in states]})  # noqa: E731
    assert run(("completed", "success"), ("completed", "failure")) == "red" and run(("completed", "success"), ("queued", None)) == "waiting"
    assert run(("completed", "success")) == "green" and run() == "waiting"


def test_an_unclear_vote_is_no_vote():
    facts = dict(number=7, title="T", about="", diff="", files="", others="")
    assert ballot.cast(lambda p: "CASES: x\nVOTE: **no**\nWHY: It breaks.", "Me.", "marsbarn", facts, "green") == ("no", "It breaks.")
    assert ballot.cast(lambda p: "I like it", "Me.", "marsbarn", facts, "green") is None


@pytest.fixture
def forum(monkeypatch):
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    talk = dict(thread(*[said(m, "hi", at=now) for m in ROLL]), body="*Posted by **zion-coder-01***\n\n---\n\nA barn.", number=1, id="T")
    world = {"threads": [talk], "opened": [], "said": [], "on_pr": [], "sha": "abc", "checks": "success"}

    def get(path):
        if "check-runs" in path:
            return {"check_runs": [{"status": "completed", "conclusion": world["checks"]}]}
        if "compare/" in path:
            return {"files": [{"filename": "a.py", "status": "added", "patch": "+x"}], "behind_by": 0}
        if path.endswith("pulls/7"):
            return dict(PR, state="open", mergeable_state="clean")
        if "/files" in path:
            return [{"filename": "a.py", "status": "added", "patch": "+y" if world["sha"] == "changed" else "+x"}]
        return [dict(PR, head=dict(PR["head"], sha=world["sha"]))]
    monkeypatch.setattr(ballot.ce, "github_graphql", lambda q, v: {"data": {"repository": {
        "discussionCategories": {"nodes": [{"slug": "marsbarn", "id": "C"}]}, "discussions": {"nodes": world["threads"], "pageInfo": {"endCursor": None}}}}})
    monkeypatch.setattr(ballot.ce, "get_repo_id", lambda: "R")
    monkeypatch.setattr(ballot.ce, "build_rich_persona", lambda *a: "Me.")
    monkeypatch.setattr(ballot.ce, "create_discussion", lambda r, c, title, body: world["opened"].append(body) or world["threads"].append(
        dict(thread(), body=body, id="B", createdAt=now)) or {"number": 50})
    monkeypatch.setattr(ballot.ce, "add_discussion_comment", lambda i, body: world["said"].append(body) or world["threads"][-1]["comments"]["nodes"].append(
        {"body": body, "createdAt": now, "author": {"login": "owner"}, "replies": {"nodes": []}}))
    monkeypatch.setattr(ballot.ce, "contribution_client", lambda: type("C", (), {"_request_json": lambda self, m, url, payload=None: world["on_pr"].append((m, url, payload))})())
    monkeypatch.setattr(ballot.fn, "ask_model", lambda p, m, env: "SOUND" if "truthfully" in p else "TITLE: Vote: x?\nBODY:\nIt breaks." if "keeper of" in p
                        else "CASES: c\nVOTE: yes\nWHY: It holds.")
    monkeypatch.setenv("BALLOT_VOTERS", "model-a,model-b")
    world["step"] = lambda: ballot.run("marsbarn", "Barn", "owner/barn", "owner", Path("."), {}, False, get)
    return world


def test_a_vote_runs_from_the_opening_to_the_result(forum, monkeypatch):
    monkeypatch.setattr(ballot, "VOTES_PER_RUN", 3)
    assert forum["step"]() == "opened #50 on owner/barn#7"
    assert forum["step"]() == "#50: 3 of 5 have voted"
    assert forum["step"]() == "#50: passed" and "5 said yes, 0 said no, of 5 members." in forum["said"][-1]
    assert [x[:2] for x in forum["on_pr"]] == [("POST", "https://api.github.com/repos/owner/barn/issues/7/comments")]   # nothing goes in before the result is recorded
    assert forum["step"]() == "r/marsbarn: nothing to vote on" and len(forum["opened"]) == 1
    assert forum["on_pr"][1:] == [("PUT", "https://api.github.com/repos/owner/barn/pulls/7/merge", {"sha": "abc", "merge_method": "squash"})]
    assert "**It's in.**" in forum["said"][-1]
    forum["sha"] = "changed"
    assert forum["step"]() == "opened #50 on owner/barn#7" and len(forum["opened"]) == 2


def test_a_majority_cannot_pass_red_tests(forum):
    forum["step"]()
    forum["checks"] = "failure"
    assert forum["step"]() == "#50: failed"
    forum["checks"] = "success"
    forum["step"]()
    assert not [x for x in forum["on_pr"] if x[0] == "PUT"]


def test_a_winner_that_cannot_go_in_yet_does_not_stop_the_next_vote(forum, monkeypatch):
    forum["step"]()
    forum["step"]()

    def missing(*a):
        raise RuntimeError("404: no approve-voted.yml there yet")
    monkeypatch.setattr(ballot, "let_in", missing)
    assert forum["step"]() == "r/marsbarn: nothing to vote on"


def barn(**now):
    """A project that answers like GitHub: rules met only when the tests are green and this exact commit is approved."""
    w = dict(dict(head="v", behind=0, checks="success", approved=None, patch="@@ -1 +1 @@\n old\n+x", state="open", done=[]), **now)

    def get(path):
        if "check-runs" in path:
            return {"check_runs": [{"status": "completed", "conclusion": w["checks"]}]}
        if "/compare/main..." in path:
            return {"files": [{"filename": "a.py", "status": "modified", "patch": "@@ -1 +1 @@\n old\n+x"}], "behind_by": w["behind"]}
        if "/files" in path:
            return [{"filename": "a.py", "status": "modified", "patch": w["patch"]}]
        if "/reviews" in path:
            return [{"state": "APPROVED", "commit_id": w["approved"]}] if w["approved"] else []
        return dict(PR, state=w["state"], head={"sha": w["head"]}, mergeable_state="clean" if w["approved"] == w["head"] and not w["behind"] else "blocked")

    def do(method, path, payload):
        w["done"].append(path.rsplit("/", 1)[1])
        if path.endswith("update-branch"):
            w.update(head="v2", behind=0, patch="@@ -9 +9 @@\n moved\n+x")
        elif path.endswith("dispatches"):
            assert payload["inputs"] == {"pr": "7", "voted": "v", "head": w["head"]}
            w["approved"] = w["head"]
        else:
            assert payload["sha"] == w["head"] == w["approved"]
    return w, get, do


@pytest.mark.parametrize("now, said, done", [
    (dict(), "in", ["dispatches", "merge"]),
    (dict(behind=2), "in", ["update-branch", "dispatches", "merge"]),
    (dict(behind=2, approved="v"), "in", ["update-branch", "dispatches", "merge"]),    # an approval of the older commit does not count
    (dict(checks="failure"), "stuck: its tests are red", []),
    (dict(head="v3", patch="+x\n+more"), "stuck: it is not the change they voted on any more", []),
    (dict(state="closed"), "stuck: it is not the change they voted on any more", []),
])
def test_a_winner_goes_in_by_the_rules_or_not_at_all(monkeypatch, now, said, done):
    monkeypatch.setattr(ballot.time, "sleep", lambda s: None)
    w, get, do = barn(**now)
    assert ballot.let_in("owner/barn", "v", 7, get, do) == said and w["done"] == done


def test_an_approval_that_never_comes_is_asked_for_once_and_never_forced(monkeypatch):
    monkeypatch.setattr(ballot.time, "sleep", lambda s: None)
    w, get, do = barn()
    assert ballot.let_in("owner/barn", "v", 7, get, lambda *a: w["done"].append(a[1].rsplit("/", 1)[1])) == "approval"
    assert w["done"] == ["dispatches"]


def test_the_result_says_whose_minds_the_votes_were():
    by = lambda who, yes, model: said(who, "Because.\n\n<sub>Voted by {}, without seeing the other votes.</sub>\n{}".format(model, ballot.mark("vote", dict(sha="abc", vote="yes" if yes else "no"))))  # noqa: E731
    d = thread(by(ROLL[0], True, "m-1.2"), by(ROLL[1], True, "n-3"), by(ROLL[2], False, "m-1.2"), by(ROLL[0], False, "n-3"), by("zion-poet-01", True, "n-3"))
    assert ballot.minds(d, "owner") == {"m-1.2": [1, 1], "n-3": [1, 0]}
    text = ballot.result_text("passed", ballot.votes(d, "owner"), ROLL, {}, {"sha": "abc"}, "green", ballot.minds(d, "owner"))
    assert "2 AI models cast the votes in turn. m-1.2: 1 yes, 1 no; n-3: 1 yes, 0 no." in text
