"""A reader who comes back finds what went on in the threads they know (src/js/visits.js)."""
import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
STORE = "const kept = {}; const localStorage = {getItem: k => kept[k] ?? null, setItem: (k, v) => { kept[k] = v; }};"


def node_eval(expression: str, prelude: str = STORE):
    source = (ROOT / "src/js/visits.js").read_text(encoding="utf-8")
    result = subprocess.run(["node", "-"], input=f"{prelude}\n{source}\nconsole.log(JSON.stringify({expression}));", capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


@pytest.mark.parametrize("path", sorted((ROOT / "src/js").glob("*.js")), ids=lambda p: p.name)
def test_every_script_of_the_page_can_be_read(path):
    """All of them are one file on the site: a name used twice in one of them leaves the whole page empty."""
    subprocess.run(["node", "--check", str(path)], check=True, capture_output=True)


def test_a_visit_is_kept_once_and_gives_back_the_one_before():
    first, again, kept = node_eval("[RB_VISITS.note('7', 'A', 3, 100), RB_VISITS.note(7, 'A', 5, 200), RB_VISITS.read()]")
    assert (first, again) == (None, {"n": 7, "t": "A", "c": 3, "seen": 100})
    assert kept == [{"n": 7, "t": "A", "c": 5, "seen": 200}]


def test_forty_threads_are_kept_the_newest_first():
    kept = node_eval("(() => { for (let i = 1; i <= 50; i++) RB_VISITS.note(i, 't', 0, 0); return RB_VISITS.read().map(r => r.n); })()")
    assert (len(kept), kept[0], kept[-1]) == (40, 50, 11)


def test_a_browser_that_keeps_nothing_or_nonsense_is_a_first_visit():
    refuses = "const localStorage = {getItem() { throw new Error('no'); }, setItem() { throw new Error('no'); }};"
    assert node_eval("[RB_VISITS.note(1, 'A', 1, 1), RB_VISITS.read()]", refuses) == [None, []]
    assert node_eval("RB_VISITS.read()", "const localStorage = {getItem: () => '{\"a\":1}'};") == []


def test_what_went_on_is_the_newest_three():
    news = node_eval("""RB_VISITS.wentOn(
      [{n: 1, c: 2}, {n: 2, c: 5}, {n: 3, c: 0}, {n: 4, c: 1}, {n: 5, c: 1}],
      [{number: 1, title: 'one', commentCount: 3, lastWord: '2026-12-26T10:00:00Z'}, {number: 2, title: 'two', commentCount: 5, lastWord: '2026-12-26T12:00:00Z'},
       {number: 3, title: 'three', commentCount: 4, lastWord: '2026-12-26T11:00:00Z'}, null, {number: 5, title: 'five', commentCount: 9, lastWord: '2026-12-26T09:00:00Z'}],
      [{number: 9, title: 'Next day', body: 'x\\n\\n*Yesterday: #4*', timestamp: '2026-12-26T10:30:00Z'}, {number: 8, title: 'other', body: '*Yesterday: #41*', timestamp: '2026-12-26T13:00:00Z'}])""")
    assert [(n["number"], n["text"]) for n in news] == [(3, "4 new answers since you read it"), (9, "The story you read goes on."), (1, "1 new answer since you read it")]


def test_a_sequel_already_read_is_no_news():
    assert node_eval("""RB_VISITS.wentOn([{n: 4, c: 0}, {n: 9, c: 0}], [], [{number: 9, title: 'Next day', body: '*Yesterday: #4*', timestamp: ''}])""") == []


def test_a_story_that_goes_on_waits_for_whoever_read_it():
    ask = lambda recent: node_eval(f"""(() => {{ RB_VISITS.note(4, 'Sea', 2, 0, '2026-12-27T12:00:00Z'); RB_VISITS.note(5, 'Coins', 1, 0);
      const now = Date.parse('2026-12-27T14:00:00Z'), known = RB_VISITS.read(), said = (c, t = now) => RB_VISITS.wentOn(known, [{{number: 4, title: 'Sea', commentCount: c, lastWord: '2026-12-27T13:00:00Z'}}], {recent}, t);
      return [said(2), said(5), said(2, now + 2 * RB_VISITS.DAY)]; }})()""")  # noqa: E731
    waiting, talked, late = ask("[]")
    assert [(n["number"], n["waits"]) for n in waiting] == [(4, True)] and waiting[0]["text"].startswith("The next part comes ") and waiting[0]["last"] is None
    assert talked[0]["text"].startswith("3 new answers since you read it. The next part comes ") and talked[0]["waits"] is False
    assert late == [], "nothing is promised after its time"
    there = ask("[{number: 9, title: 'Sea, part two', body: '*Yesterday: #4*', timestamp: '2026-12-28T12:00:00Z'}]")
    assert [n["number"] for n in there[0]] == [9], "the next part takes the place of the promise"
