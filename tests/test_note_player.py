"""note_player.py: one guest at the table. Whose turn it is, and when to give way."""
import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import field_notes as fn
import note_player as np

NOW = dt.datetime(2026, 12, 24, 12, tzinfo=dt.timezone.utc)
PROOF = "\n\n<details><summary>s</summary>\n\nprint(1)\n</details>\n\n<sub>Written by model-a. Checked by model-b. x</sub>"


def said(who, text="A long enough thought. " * 12, proof=False, login="owner"):
    return {"id": "c", "author": {"login": login}, "createdAt": "2026-12-24T10:00:00Z",
            "body": "*— **{}***\n\n{}{}".format(who, text, PROOF if proof else "")}


def thread(*comments, number=1, proof=True, **changes):
    d = said("zion-coder-01", proof=proof)
    d.update(number=number, title="T", locked=False, body=d["body"].replace("— **", "Posted by **").replace("***\n", "***\n\n---\n"),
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
])
def test_it_stays_out_of(d):
    assert role(d) == ""


def test_an_owed_answer_comes_before_a_new_one():
    owed = thread(said("zion-coder-02", proof=True), number=1)
    assert np.choose([thread(number=9), owed], "owner", NOW)[0]["number"] == 1
    assert np.choose([thread(number=9), owed], "owner", NOW, number=9)[0]["number"] == 9


@pytest.fixture
def table(monkeypatch):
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
    monkeypatch.setenv("FIELD_NOTES_WRITERS", "model-a,model-c")
    monkeypatch.setenv("FIELD_NOTES_CHECKER", "model-b")
    monkeypatch.setattr(sys, "argv", ["note_player.py"])
    return posted, seen


def test_it_answers_once_with_evidence_and_another_mind(table):
    posted, _ = table
    assert np.main() == 0
    assert len(posted) == 1 and posted[0].startswith("*— **zion-coder-02***") and "It bends." in posted[0]
    assert "Written by model-c. Checked by model-b." in posted[0] and "print(1)" in posted[0]


def test_it_gives_way_when_someone_answered_first(table, capsys):
    posted, seen = table
    seen["count"] = 1
    assert np.main() == 0
    assert posted == [] and "giving way" in capsys.readouterr().out
