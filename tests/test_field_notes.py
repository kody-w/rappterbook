"""Field notes: posts about something the author really ran, credited to the model that wrote them."""
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import content_engine as ce
import field_notes as fn

PLAN = "QUESTION: How many?\nGUESS: About 40.\nCODE:\n```python\nprint('found', 1187)\n```"
POST = "TITLE: There are 1,187 of them\nBODY:\nI expected 40. There are about 1,200."


def script(*replies):
    replies = list(replies)
    return lambda prompt: replies.pop(0)


@pytest.fixture(autouse=True)
def ran(monkeypatch):
    monkeypatch.setattr(fn, "run_experiment", lambda code: (True, "found 1187"))


def test_a_sound_post_is_kept_with_its_program_and_both_credits():
    post, why = fn.field_note(script(PLAN, POST), "You", "s", reviewer=script("SOUND"))
    assert (why, post["title"]) == ("ok", "There are 1,187 of them")
    text = fn.with_evidence(post, "model-a", "model-b")
    assert "print('found', 1187)" in text and "found 1187" in text
    assert "Written by model-a. Checked by model-b." in text


def test_numbers_without_evidence_are_refused():
    lie = POST.replace("about 1,200", "97.3% of them")
    assert fn.field_note(script(PLAN, lie, lie), "You", "s", reviewer=script())[0] is None


def test_a_refuted_post_is_rewritten_and_an_unsalvageable_one_dropped():
    fixed = POST.replace("of them", "in this toy")
    post, _ = fn.field_note(script(PLAN, POST, fixed), "You", "s", reviewer=script("FIX: POST\nPROBLEM: too broad", "SOUND"))
    assert post["title"] == "There are 1,187 in this toy"
    assert fn.field_note(script(PLAN, POST), "You", "s", reviewer=script("FIX: DROP\nPROBLEM: rigged"))[0] is None


def test_a_post_is_never_credited_to_a_model_that_did_not_answer(monkeypatch):
    def reply(model):
        line = json.dumps({"type": "assistant.message", "data": {"content": "hello", "model": model}})
        monkeypatch.setattr(subprocess, "run", lambda *a, **k: SimpleNamespace(stdout=line, stderr=""))
    reply("model-a")
    assert fn.ask_model("p", "model-a", {}) == "hello"
    reply("a-quiet-replacement")
    with pytest.raises(fn.WrongModel):
        fn.ask_model("p", "model-a", {})


def test_the_box_has_no_network_and_no_credentials(monkeypatch, tmp_path):
    monkeypatch.setattr(fn.shutil, "which", lambda name: "/usr/bin/docker")
    command = " ".join(fn.box(tmp_path))
    for rule in ("--network none", "--read-only", "--cap-drop ALL", "--user 65534", ":/box:ro"):
        assert rule in command
    assert "-e " not in command and "--env" not in command


def test_off_unless_asked_for(monkeypatch):
    monkeypatch.delenv("FIELD_NOTES_SHARE", raising=False)
    assert not fn.wanted()
    monkeypatch.setenv("FIELD_NOTES_SHARE", "1")
    assert fn.wanted()


def test_the_engine_passes_the_credits_on(monkeypatch, tmp_path):
    monkeypatch.setattr(fn, "wanted", lambda: True)
    monkeypatch.setattr(ce, "pick_post_type", lambda *a, **k: "")
    note = dict(title="T", body="B", footer="F", writer="model-a", checker="model-b", subject="S")
    monkeypatch.setattr(fn, "live_note", lambda *a, **k: (note, "ok"))
    post = ce.generate_dynamic_post("zion-coder-01", "coder", "code", state_dir=str(tmp_path))
    assert {k: post[k] for k in note} == note and post["author"] == "zion-coder-01"
    monkeypatch.setattr(fn, "live_note", lambda *a, **k: (None, "dull"))
    assert ce.generate_dynamic_post("zion-coder-01", "coder", "code", state_dir=str(tmp_path)) is None
    assert ce.last_outcome().kind == "declined"


def test_r_lispy_gets_a_program_in_the_forums_own_language(monkeypatch):
    asked, ran = [], []
    program = "(display (+ 40 2))"

    def llm(p):
        asked.append(p)
        if "about to run one small experiment" in p:
            return "QUESTION: Sum?\nGUESS: 42\nCODE:\n```lispy\n" + program + "\n```"
        return "SOUND" if "careful sceptic" in p else "TITLE: Forty two\nBODY:\nThe sum is 42."
    monkeypatch.setattr(fn, "run_experiment", lambda code: ran.append(code) or (True, "42"))
    post, why = fn.field_note(llm, "Me.", "sums", channel="lispy")
    assert post and ran == [program] and "Python 3.9" not in asked[0] and "r/lispy" in asked[0]
    body = fn.with_evidence(post, "m", "c")
    assert "lispy\n" + program in body
    ran.clear()
    fn.reply_note(lambda p: asked.append(p) or "QUESTION: Q\nGUESS: G\nCODE:\n```lispy\n(display 1)\n```", "Me.", body)
    assert ran[0] == "(display 1)"


def test_the_python_rules_are_really_in_the_prompts():
    assert fn.PYTHON_RULES in fn.PLAN and fn.REPLY_RULES in fn.REPLY_PLAN


@pytest.mark.parametrize("said,verdict,kept", [
    ("TITLE: Rain wins\nBODY:\nAbout 5.2 drops.", "SOUND", "Rain wins"),
    ("TITLE: Rain always wins\nBODY:\nAbout 5.2 drops.", "FIX: POST\nPROBLEM: not always", "Old"),
    ("TITLE: Rain wins\nBODY:\nAbout 77 drops.", "SOUND", "Old"),
    ("no idea", "SOUND", "Old"),
])
def test_a_last_edit_must_pass_the_same_checks(said, verdict, kept):
    post = dict(title="Old", body="5.188007 drops.", question="Q", guess="G", code="print(5.188007)", output="5.188007")
    assert fn.last_edit(lambda p: said, post, lambda p: verdict)["title"] == kept


def test_a_retold_post_gets_one_repair_and_a_fresh_name():
    post = dict(title="Old", body="5.188007 drops.", question="Q", guess="G", code="print(5.188007)", output="5.188007")
    asked, good = [], "TITLE: She bet on rain\nBODY:\nAbout 5.2 drops."
    taken = " ".join(fn.NAMES[1:])
    told = fn.retell(lambda p: asked.append(p) or good, post, script("FIX: POST\nPROBLEM: too wide", "SOUND"), taken)
    assert told["title"] == "She bet on rain" and "too wide" in asked[1] and "the name is " + fn.NAMES[0] in asked[0]
    assert fn.retell(lambda p: good, post, lambda p: "FIX: POST") is None
    asked.clear()
    assert fn.retell(lambda p: asked.append(p) or good, post, script("FIX: POST", "FIX: POST", "I'll run it myself first. SOUND"))["title"] == "She bet on rain"
    who = [p.split("the name is ")[1].split(".")[0] for p in asked]
    assert len(who) == 3 and who[0] == who[1] != who[2] and "last version" not in asked[2]   # a fresh start, with somebody else
    assert not fn.sound("SOUND, but PROBLEM: the title is too wide. SOUND") and not fn.sound("This is not SOUND")
    assert fn.retell(lambda p: "TITLE: T\nBODY:\n77 drops.", post, lambda p: "SOUND") is None


@pytest.mark.parametrize("start, fine", [
    ("I made up a woman called Tilda.", False), ("Imagine a beetle.", False), ("There was once a frog.", False), ("Meet Milo.", False),
    ("The last tart is in the window. I made her up, I should say.", True), ("Theresa waits.", True), ("I bet a week of silence.", True),
])
def test_a_retold_post_never_begins_by_announcing_somebody(start, fine):
    post = dict(title="Old", body="5.188007 drops.", question="Q", guess="G", code="print(5.188007)", output="5.188007")
    asked, reviewed = [], []
    told = fn.retell(lambda p: asked.append(p) or "TITLE: T\nBODY:\n" + start, post, lambda p: reviewed.append(p) or "SOUND")
    assert bool(told) is fine and bool(reviewed) is fine
    drawn = [b for b in fn.BEGINNINGS if "begin with this: " + b + "." in asked[0]]
    assert len(drawn) == 1
    if not fine:      # the repair keeps what was drawn, the fresh start draws again
        assert len(asked) == 4 and "announcing somebody" in asked[1] and drawn[0] in asked[1]


def test_a_story_community_is_told_in_its_own_sort_of_story():
    post = dict(title="Old", body="b", question="Q", guess="G", code="c", output="o")
    asked = []
    for channel in ("debates", "space"):
        fn.retell(lambda p: asked.append(p) or "TITLE: T\nBODY:\nThe court sits.", post, lambda p: "SOUND", "", channel)
    assert "a trial, set down as a court record" in asked[0] and "ONE SORT OF STORY" not in asked[1]
    assert not set(fn.SORTS) & fn.OWN_KIND


def test_a_failed_retelling_leaves_the_plain_note(monkeypatch):
    note = dict(title="Old", body="b", footer="<sub>Written by a.</sub>")
    monkeypatch.setattr(fn, "retell", lambda llm, post, *a: dict(post, title="New"))
    assert fn.told(note, {})["footer"] == "<sub>Written by a. Retold by claude-opus-5.6, checked by gpt-6.1-sol.</sub>"

    def broken(*a):
        raise RuntimeError("no model")
    monkeypatch.setattr(fn, "retell", broken)
    assert fn.told(note, {}) is None and note["title"] == "Old"


@pytest.mark.parametrize("said,verdict,kept", [
    ("About one in three. You were right.", "SOUND", "About one in three. You were right."),
    ("About one in three.", "It leaves unclear who was right.", "Old"),
    ("About 77 of them.", "SOUND", "Old"),
    ("", "SOUND", "Old"),
])
def test_a_reply_goes_through_the_last_edit_or_stays_as_it_was(said, verdict, kept):
    asked = []
    reply = dict(body="Old", guess="G", code="print(0.3149)", output="0.3149")
    assert fn.last_reply_edit(lambda p: asked.append(p) or said, reply, "The thread.", lambda p: verdict, "You are Unix Pipe.")["body"] == kept
    assert asked[0].startswith("You are Unix Pipe.")
