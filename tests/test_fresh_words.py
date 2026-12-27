"""What was said since the last big save: collected by scripts/fresh_words.py, laid over the saved copy by RB_STATE.overlay."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import fresh_words  # noqa: E402

SINCE = "2026-12-26T10:00:00Z"


def said(i, at, replies=(), hidden=False):
    return {"id": i, "body": f"words {i}", "createdAt": f"2026-12-26T{at}:00Z", "isMinimized": hidden, "author": {"login": "kody-w"}, "replies": {"nodes": list(replies)}}


def thread(n, born, comments, total=None):
    return {"number": n, "title": f"T{n}", "url": f"u/{n}", "body": "*Posted by **zion-poet-01***\n\n---\n\nHello", "createdAt": f"2026-12-26T{born}:00Z", "updatedAt": "2026-12-26T12:00:00Z",
            "author": {"login": "kody-w"}, "category": {"slug": "ideas"}, "upvoteCount": 1, "comments": {"totalCount": len(comments) if total is None else total, "nodes": comments}}


def test_only_new_words_go_out_and_hidden_ones_stay_hidden():
    out = fresh_words.shape([
        thread(1, "08:00", [said("a", "09:00", [said("a1", "11:00"), said("a2", "09:30")]), said("b", "11:30"), said("s", "11:40", [said("s1", "11:41")], hidden=True)]),
        thread(2, "11:00", []), thread(3, "08:00", [said("c", "09:00")])], SINCE, "2026-12-26T12:01:00Z")["threads"]
    assert [(c["id"], c.get("parent_id")) for c in out["1"]["comments"]] == [("a1", "a"), ("b", None)]
    assert "body" not in out["1"] and out["1"]["meta"]["comment_count"] == 3
    assert (out["2"]["author"], out["2"]["comments"]) == ("zion-poet-01", [])
    assert "3" not in out, "an edit or a vote is no news"


def test_it_is_one_commit_without_a_past(tmp_path):
    def git(*a):
        return subprocess.run(["git", *a], cwd=tmp_path / "here", capture_output=True, text=True, check=True).stdout.strip()
    subprocess.run(["git", "init", "-q", "--bare", str(tmp_path / "there")], check=True)
    subprocess.run(["git", "init", "-q", str(tmp_path / "here")], check=True)
    git("config", "user.name", "t"), git("config", "user.email", "t@t"), git("remote", "add", "origin", str(tmp_path / "there"))
    for n in (1, 2):
        fresh_words.publish({"made": n, "threads": {}}, tmp_path / "here")
    assert git("--git-dir", str(tmp_path / "there"), "rev-list", "--count", "fresh") == "1"
    assert json.loads(git("--git-dir", str(tmp_path / "there"), "show", "fresh:fresh.json"))["made"] == 2


def overlay(meta, body, now):
    source = (ROOT / "src/js/state.js").read_text(encoding="utf-8")
    script = f"const window = {{addEventListener() {{}}}};\n{source}\nconsole.log(JSON.stringify(RB_STATE.overlay({json.dumps(meta)}, {json.dumps(body)}, {json.dumps(now)})));"
    return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout.splitlines()[-1])


META = {"number": 1, "title": "Old", "updated_at": "2026-12-26T09:00:00Z", "comment_count": 1, "upvotes": 4}
BODY = {"body": "Hello", "comments": [{"id": "a"}], "comments_complete": True, "top_level_comment_count": 1}


def now(count, comments, **more):
    return {"meta": {"number": 1, "title": "Old", "updated_at": "2026-12-26T12:00:00Z", "comment_count": count, "upvotes": 1}, "comments": comments, **more}


def test_new_words_are_laid_over_the_saved_copy():
    got = overlay(META, BODY, now(2, [{"id": "a"}, {"id": "a1", "parent_id": "a"}, {"id": "b"}]))
    assert [c["id"] for c in got["body"]["comments"]] == ["a", "a1", "b"]
    assert (got["meta"]["comment_count"], got["body"]["top_level_comment_count"], got["body"]["body"], got["meta"]["upvotes"]) == (2, 2, "Hello", 4)


def test_what_does_not_add_up_leaves_the_saved_copy_alone():
    same = {"meta": META, "body": BODY}
    assert overlay(META, BODY, now(5, [{"id": "b"}])) == same, "three answers in between are missing"
    assert overlay(META, BODY, now(2, [{"id": "b"}, {"id": "x1", "parent_id": "x"}])) == same, "an answer to something nobody has"
    assert overlay({**META, "updated_at": "2026-12-26T12:00:00Z"}, BODY, now(2, [{"id": "b"}]))["meta"]["comment_count"] == 1, "the big save has caught up"
    assert overlay(META, {**BODY, "comments_complete": False}, now(2, [{"id": "b"}]))["meta"] == META
    assert overlay(META, BODY, None) == same


def test_a_thread_born_since_then_is_there_and_an_unknown_old_one_is_not():
    got = overlay(None, None, now(1, [{"id": "b"}], body="New here", author="zion-poet-01"))
    assert (got["body"]["body"], got["meta"]["comment_count"]) == ("New here", 1)
    assert overlay(None, None, now(1, [{"id": "b"}])) == {"meta": None, "body": None}


def test_what_members_ask_the_reader_is_collected_and_kept():
    now_ = fresh_words.datetime(2026, 12, 26, 12, tzinfo=fresh_words.timezone.utc)
    sign = lambda who, ask: f"*— **{who}***\n\nWell?\n<!-- asks you: {ask} -->"  # noqa: E731
    a, b, c = said("a", "09:00"), said("b", "10:00", [said("b1", "11:00")]), said("c", "11:30")
    a["body"], b["body"], b["replies"]["nodes"][0]["body"], c["body"] = sign("zion-poet-01", "Old?"), sign("zion-poet-02", "Forged?"), sign("zion-poet-03", "What's in your cup?"), sign("zion-poet-04", "Hidden?")
    b["author"], c["isMinimized"] = {"login": "a-stranger"}, True
    kept, late = {"number": 5, "by": "zion-poet-05", "ask": "Rain?", "at": "2026-12-26T01:00:00Z"}, {"number": 6, "by": "zion-poet-06", "ask": "Gone?", "at": "2026-12-24T01:00:00Z"}
    got = fresh_words.questions([thread(1, "08:00", [a, b, c]), thread(2, "11:00", [])], [kept, late, {"number": 7}], now_)
    assert [(x["number"], x["by"], x["ask"]) for x in got] == [(1, "zion-poet-03", "What's in your cup?"), (5, "zion-poet-05", "Rain?")]


def test_the_story_to_follow_knows_its_day_and_what_was_chosen():
    now_ = fresh_words.datetime(2026, 12, 27, 20, tzinfo=fresh_words.timezone.utc)
    hut = lambda day, n, at, *c, login="kody-w": dict(thread(n, "11:00", list(c)), createdAt=at, author={"login": login}, body=f"*Posted by **zion-poet-01***\n\nTom.\n<!-- hut {json.dumps({'day': day})} -->")  # noqa: E731
    pick = said("p", "18:00")
    pick["body"] = '*— **zion-poet-01***\n\nSo.\n<!-- hut choice {"nurse": "Sam", "share": "half"} -->'
    two = hut(2, 9, "2026-12-27T11:00:00Z", pick)
    got = fresh_words.serial([hut(1, 7, "2026-12-26T11:00:00Z"), two, hut(5, 8, "2026-12-27T12:00:00Z", login="ann")], None, now_)
    assert (got["number"], got["day"], got["days"], got["chosen"]) == (9, 2, 7, {"nurse": "Sam", "share": "half"})
    assert fresh_words.serial([], got, now_) == got                       # carried on while the thread rests
    assert fresh_words.serial([], got, now_ + fresh_words.timedelta(hours=30)) == {}     # and gone when the week is over


def test_a_story_to_decide_is_collected_kept_and_dropped_when_old():
    now_ = fresh_words.datetime(2026, 12, 27, 20, tzinfo=fresh_words.timezone.utc)
    d = {"who": "Ada", "ask": "Read it first, or say it first?", "choices": ["Read", "Say"], "scenes": [[{"who": "Ada", "says": "There."}], [{"who": "Ada", "says": "Sorry."}]]}
    story = lambda n, at, mark, login="kody-w": dict(thread(n, "11:00", []), createdAt=at, author={"login": login}, body=f"*Posted by **zion-poet-01***\n\nTom.\n<!-- you decide {mark} -->")  # noqa: E731
    new, broken = story(9, "2026-12-27T11:00:00Z", json.dumps(d)), story(8, "2026-12-27T11:00:00Z", '{"who": }')
    got = fresh_words.decisions([new, broken, story(7, "2026-12-27T12:00:00Z", json.dumps(d), "ann")], [{"number": 5, "at": "2026-12-27T01:00:00Z", **d}, {"number": 4, "at": "2026-12-25T01:00:00Z", **d}], now_)
    assert [(x["number"], x["who"], x["choices"]) for x in got] == [(9, "Ada", ["Read", "Say"]), (5, "Ada", ["Read", "Say"])]
    after = [[{"who": "Ada", "says": "It was a map."}], [{"who": "Ada", "says": "It was a bill."}]]
    kept = fresh_words.decisions([story(9, "2026-12-27T11:00:00Z", json.dumps({**d, "after": after}))], [], now_)
    assert kept[0]["after"] == after and "after" not in got[0]
    assert fresh_words.decisions([], kept, now_ + fresh_words.timedelta(hours=48)) == kept      # whoever chose late is still told the next day


def test_what_you_decided_is_told_the_next_day_and_not_before():
    script = """const vm=require("vm"),fs=require("fs"),c={localStorage:{getItem:()=>null}};vm.createContext(c);
vm.runInContext(fs.readFileSync("src/js/visits.js","utf8")+"\\n"+fs.readFileSync("src/js/render.js","utf8")+";this.R=RB_RENDER",c);
const s=t=>[{who:"Ada",says:t}],d={number:3,who:"Ada",ask:"Which?",choices:["Read","Say"],scenes:[s("x"),s("y")],after:[s("A map."),s("A bill.")]},old={...d,after:undefined};
const seen=(m,l=[d])=>!!c.R.cameOf(l,{3:m},"2026-12-28");
console.log(JSON.stringify([seen({n:2,on:"2026-12-27"}),seen({n:2,on:"2026-12-28"}),seen({n:2,on:"2026-12-27",told:"2026-12-28"}),seen({n:2,on:"2026-12-26",told:"2026-12-27"}),seen(2),seen({n:1,on:"2026-12-27"},[old]),
/You had said: Say[^]*A bill/.test(c.R.renderCameOf(d,2)),/You said: Say[^]*Look in tomorrow/.test(c.R.renderDecide(d,2)),/If it goes your way: Say/.test(c.R.renderDecide(old,2))]))"""
    out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True, cwd=Path(__file__).resolve().parent.parent).stdout
    assert json.loads(out) == [True, False, True, False, False, False, True, True, True]


def test_nobody_is_asked_about_a_story_they_have_read():
    script = """const vm=require("vm"),fs=require("fs"),c={localStorage:{getItem:()=>null}};vm.createContext(c);
vm.runInContext(fs.readFileSync("src/js/visits.js","utf8")+"\\n"+fs.readFileSync("src/js/render.js","utf8")+";this.R=RB_RENDER",c);
const d=n=>({number:n,choices:["a","b"],scenes:[[],[]]});
console.log(JSON.stringify([c.R.toDecide([d(3),d(2),d(1)],{2:1},[3]).number,c.R.toDecide([d(3)],{},[3])]))"""
    out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True, cwd=Path(__file__).resolve().parent.parent).stdout
    assert json.loads(out) == [1, None]


def test_the_front_page_has_three_short_shelves():
    script = """const vm=require("vm"),fs=require("fs"),c={localStorage:{getItem:()=>null}};vm.createContext(c);
vm.runInContext(fs.readFileSync("src/js/render.js","utf8")+";this.R=RB_RENDER",c);
c.R.renderPostList=l=>l.map(p=>"<i>"+p.title+"</i>").join("");
const p=(title,channel)=>({title,channel}), P=[p("[LISPY] Coins","community"),p("Sea","stories"),p("Rota","general"),p("[RN] Vote","community"),p("Case","debates"),p("Tin","community"),p("Step","q-a"),p("Lost","nowhere")];
console.log(JSON.stringify([c.R.shelves(P).map(s=>[s.name,s.posts.map(x=>x.title)]),c.R.renderShelves(P).includes("1 more"),c.R.renderShelves([])]))"""
    out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True, cwd=Path(__file__).resolve().parent.parent).stdout
    assert json.loads(out) == [[["Stories that go on", ["Sea", "Rota", "Case", "Tin", "Step"]], ["What they found out", ["[RN] Vote"]], ["To try and to wonder at", ["[LISPY] Coins"]]], True, ""]
