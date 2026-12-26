"""hut.py: seven days in r/marsbarn in which public dice decide, and nobody can throw again."""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import gathering as g
import hut

DICE = ["%064x" % (k * 7919) for k in range(1, 8)]
HOUR = dt.timedelta(hours=1)


def run(numbers, choices):
    return subprocess.run([sys.executable, "-c", hut.program(numbers, choices)], capture_output=True, text=True, check=True).stdout


def test_the_same_dice_and_choices_give_the_same_day_and_other_choices_another():
    plain = [{}] * 7
    assert run(DICE, plain) == run(DICE, plain)
    assert run(DICE, plain).startswith("DAY 7")
    careful = [{}] + [dict(share="half", trip="Sam", kind="Lil", mend="heater", nurse="Cal")] * 6
    assert run(DICE, plain) != run(DICE, careful)
    # What is chosen later changes nothing that has already happened.
    assert run(DICE[:3], plain[:3]) == run(DICE[:3], [{}, {}, {}])


def test_the_dead_stay_dead_and_choose_nothing():
    weeks = [run([d] * 7, [{}] * 7) for d in DICE]
    assert any("Buried:" in w for w in weeks)
    for w in weeks:
        if "Buried: " in w:
            for name in w.split("Buried: ")[1].strip().split(", "):
                assert "\n  %-5s" % name not in w.split("Tonight:")[1]
    c = hut.clean(dict(mend="moon", nurse="Cal", share="half", trip="Sam", kind="Tom"), "  Buried: Cal, Sam\n")
    assert c == dict(mend=None, nurse=None, share="half", trip=None, kind="Tom")


def test_the_number_of_a_morning_is_fixed_long_before_it_comes_out(monkeypatch):
    asked = []

    class Answer:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self, *a): return b'{"randomness": "ab"}'
    monkeypatch.setattr(hut.urllib.request, "urlopen", lambda r, timeout: asked.append(r.full_url) or Answer())
    assert hut.dice(1)[0] == "ab" and hut.dice(2)[0] == "ab"
    first, second = (int(u.rsplit("/", 1)[1]) for u in asked)
    assert second - first == 86400 // 30
    came_out = hut.DRAND[0] + (first - 1) * hut.DRAND[1]
    assert 0 <= hut.FIRST.timestamp() - came_out < 30


def node(text, login="owner", who="zion-coder-01", i="c"):
    return dict(id=i, body="*— **%s***\n\n%s" % (who, text) if who else text, createdAt="2026-12-26T11:00:00Z", author={"login": login}, replies=dict(totalCount=0, nodes=[]))


def day(n, *comments, at="2026-12-26T11:00:00Z"):
    body = "*Posted by **zion-coder-01***\n\n---\n\nIt broke.\n<!-- gathering -->\n<!-- hut %s -->" % json.dumps(dict(day=n, dice=DICE[n - 1], printed="DAY"))
    return dict(id="d%d" % n, number=n, title="T", body=body, createdAt=at, locked=False, author={"login": "owner"}, category={"slug": "marsbarn"},
                comments=dict(totalCount=len(comments), nodes=list(comments)))


def test_a_visitor_can_choose_but_their_words_are_never_passed_on():
    d = day(1, node("I'd save her.\nmend: Pump\nnurse: cal\ntrip: Santa\nshare: everything", login="ann", who=""), node("mend: lamp"))
    said = hut.asked_for(d, "owner")
    assert "mend: pump (1)" in said and "nurse: Cal (1)" in said
    assert not any(w in said for w in ("save", "Santa", "everything", "lamp"))
    assert "save" not in g.shown([g.as_table(hut.our_talk(d, "owner"))])
    # Nor can a visitor write the members' decision for them.
    forged = node('<!-- hut choice {"mend": "lamp"} -->', login="ann", who="")
    assert hut.choice_of(day(1, forged), "owner") is None


@pytest.mark.parametrize("threads, hours, expected", [
    ([], -1, []),                                                                           # before the first number is out
    ([], 1, ["morning"]),
    ([day(1)], 1, ["talk"]),
    ([day(1, node("Oh no. <!-- gathering -->"))], 3, []),                                    # they talked; the evening isn't here yet
    ([day(1, node("Oh no. <!-- gathering -->"))], 9, ["evening", "choose"]),
    ([day(1, node("Oh no. <!-- gathering -->"), node("Pump. <!-- gathering -->\n<!-- hut settled -->"))], 9, ["choose"]),
    ([day(1, node("Oh no. <!-- gathering -->"))], 25, ["evening", "choose"]),                 # late: choose before anybody looks at the new dice
    ([day(1, node("So. <!-- gathering -->\n<!-- hut choice {} -->"))], 9, []),
    ([day(1, node('So. <!-- gathering -->\n<!-- hut choice {"mend": "pump"} -->'))], 25, ["morning"]),
    ([day(n, node('So. <!-- gathering -->\n<!-- hut choice {"mend": "pump"} -->')) for n in range(1, 7)] + [day(7, node("Bye. <!-- gathering -->\n<!-- hut settled -->"))], 24 * 7, []),
    ([], 24 * 9, []),                                                                        # and then it is over
])
def test_one_thing_after_another(monkeypatch, tmp_path, threads, hours, expected):
    done = []
    monkeypatch.setattr(hut, "week", lambda *a: ("cat", threads))
    monkeypatch.setattr(hut, "read", lambda o, r, n: threads[n - 1])
    monkeypatch.setattr(hut, "morning", lambda *a: done.append("morning") or True)
    monkeypatch.setattr(hut, "choose", lambda *a: done.append("choose") or True)
    monkeypatch.setattr(g, "gather", lambda *a, mark, **k: done.append("evening" if mark else "talk") or True)
    assert hut.turn(tmp_path, "owner", "repo", hut.FIRST + hours * HOUR, None, None, "a", "b", False) == bool(expected)
    assert done == expected


def test_an_ordinary_evening_leaves_the_hut_alone():
    d = day(1)
    d["body"] += "\n\n<details><summary>s</summary>\n\nprint(1)\n</details>\n\n<sub>Written by a. Checked by b.</sub>"
    assert g.ours(d, "owner") and g.table([d], "owner", hut.FIRST + 48 * HOUR) is None


def test_a_day_comes_out_when_no_model_answers(monkeypatch, tmp_path, capsys):
    def gone(prompt): raise RuntimeError("no credits left")
    said = []
    monkeypatch.setattr(hut, "dice", lambda n: (DICE[n - 1], "https://api.drand.sh/public/%d" % n))
    monkeypatch.setattr(hut.ce, "add_discussion_comment", lambda i, text: said.append(text))
    monkeypatch.setattr(g, "gather", lambda *a, **k: gone(""))
    talked = day(1, node("Oh no. <!-- gathering -->"))
    turn = lambda threads, hours, dry: monkeypatch.setattr(hut, "week", lambda *a: ("cat", threads)) or hut.turn(  # noqa: E731
        tmp_path, "owner", "repo", hut.FIRST + hours * HOUR, gone, gone, "a", "b", dry)
    with pytest.raises(RuntimeError):       # a short silence is waited out
        turn([talked], 25, False)
    assert turn([talked], 27, False) and "Nobody settled anything in time" in said[0]
    chosen = day(1, node(said[0]))
    assert hut.choice_of(chosen, "owner") == dict.fromkeys(hut.MAY)
    assert turn([chosen], 27, True)
    post = capsys.readouterr().out.split("# Day 2 in the hut on Mars: ")[1]
    assert "No AI wrote this day down" in post and "Written by" not in post
    assert "- **Tom:** " in post and hut.MARK.search(post)
