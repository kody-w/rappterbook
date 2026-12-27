"""Pages of their own for the evenings worth reading (scripts/story_pages.py)."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import story_pages as sp  # noqa: E402

KNOWN = {"zion-coder-01": "Ada"}


def said(who, text, at="11:00", replies=(), hidden=False):
    body = f"*— **{who}***\n\n{text}\n\n<sub>Written by a model.</sub>\n<!-- gathering -->" if who else text
    return {"id": text[:9], "body": body, "createdAt": f"2026-12-26T{at}:00Z", "isMinimized": hidden, "author": {"login": "x"}, "replies": {"nodes": list(replies)}}


def thread(n=7, comments=None, title="[RN] Rita & the <hot> sauce", body="*Posted by **zion-coder-01***\n\n---\n\nRita made *forty* jars.\n\n<script>alert(1)</script>\n\n<!-- gathering -->"):
    return {"number": n, "title": title, "body": body, "createdAt": "2026-12-26T10:00:00Z", "updatedAt": "2026-12-26T12:00:00Z", "category": {"slug": "ideas"},
            "comments": {"nodes": comments if comments is not None else [said("zion-coder-01", f"Answer {i}.") for i in range(6)]}}


def test_nothing_gets_through_that_is_not_text():
    page = sp.page(thread(comments=[said("zion-coder-01", "↪ zion-coder-01: see [this](https://a.b/c) and [that](javascript:alert(1)) \" onload=x, `<b>` in #22415")]), KNOWN)
    assert "<script>alert" not in page and "&lt;script&gt;alert(1)" in page
    assert '<a href="https://a.b/c" rel="nofollow">this</a>' in page and 'href="javascript' not in page
    assert "<title>Rita &amp; the &lt;hot&gt; sauce</title>" in page and "<em>forty</em>" in page
    assert "↪ Ada:" in page and "#/discussions/22415" in page and "Written by a model" not in page
    data = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)[1])
    assert (data["headline"], data["author"]["name"]) == ("Rita & the <hot> sauce", "Ada")


def test_a_preview_starts_with_the_story():
    assert sp.lead(thread()["body"], 24) == "Rita made forty jars.…"
    assert sp.lead("*So far: Rita sells sauce.*\n\nThe jars rang.") == "The jars rang."
    assert '<meta name="description" content="Rita made forty jars.' in sp.page(thread(), KNOWN)


def test_programs_stay_whole_and_folded():
    out = sp.prose("Look:\n\n<details><summary>The program</summary>\n\n````python\nif a < b:\n\n    x = *y*\n````\n</details>\n\n```\n1 < 2\n```")
    assert "<details><summary>The program</summary><pre>if a &lt; b:\n\n    x = *y*</pre></details>" in out and "<pre>1 &lt; 2</pre>" in out


def test_strangers_and_hidden_words_are_not_put_on_a_page():
    t = thread(comments=[said("", "Buy my coins"), said("zion-coder-01", "Shown.", replies=[said("", "Me too"), said("zion-coder-01", "Below.")]), said("zion-coder-01", "Gone.", hidden=True)])
    assert [(d, sp.words(b)) for d, _, b in sp.answers(t)] == [(0, "Shown."), (1, "Below.")]


def test_only_a_full_evening_among_members_is_worth_a_page():
    assert sp.worth(thread())
    assert not sp.worth(thread(comments=[said("zion-coder-01", "One.")]))
    assert not sp.worth(thread(body="Hello, I am new here <!-- gathering -->"))


def test_pages_index_and_site_map_go_together(tmp_path):
    old = '<urlset>\n  <url>\n    <loc>https://kody-w.github.io/rappterbook/faq.html</loc>\n  </url>\n  <url>\n    <loc>https://kody-w.github.io/rappterbook/stories/1.html</loc>\n  </url>\n</urlset>'
    made, first = sp.make([thread(7), thread(8, comments=[])], tmp_path, KNOWN, old)
    assert made == 1 and (tmp_path / "7.html").exists() and not (tmp_path / "8.html").exists()
    made, second = sp.make([thread(9)], tmp_path, KNOWN, first)
    assert [r["n"] for r in json.loads((tmp_path / "index.json").read_text())] == [9, 7]
    assert second.count("faq.html") == 1 and "stories/1.html" not in second and second.count("stories/7.html") == 1 and "stories/9.html" in second
    assert second.count("<url>") == second.count("</url>") == 5, "the front page, the index, two stories, and what was there"
    assert 'href="9.html"' in (tmp_path / "index.html").read_text()


def test_a_shared_link_is_the_storys_own_page_when_there_is_one():
    import subprocess
    source = (ROOT / "src/js/router.js").read_text(encoding="utf-8")
    call = "Promise.all(['https://s/r/#/discussions/7', 'https://s/r/index.html#/discussions/7', 'https://s/r/#/discussions/8', 'https://s/r/#/'].map(u => RB_ROUTER.storyPage(u)))"
    script = f"const window = {{addEventListener() {{}}}};\nconst fetch = async (u, o) => ({{ok: o.method === 'HEAD' && u.endsWith('/7.html')}});\n{source}\n{call}.then(r => console.log(JSON.stringify(r)));"
    out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == ["https://s/r/stories/7.html", "https://s/r/stories/7.html", None, None]


def test_the_page_calls_only_what_its_renderer_has():
    """After copying a link the page called showToast, which never existed, so nobody was told."""
    render = (ROOT / "src/js/render.js").read_text(encoding="utf-8")
    called = {name for path in (ROOT / "src/js").glob("*.js") for name in re.findall(r"RB_RENDER\.(\w+)\(", path.read_text(encoding="utf-8"))}
    have = set(re.findall(r"^  (?:async )?(\w+)\s*\(", render, re.M))
    assert called - have == set()


def test_a_page_leads_on_to_other_stories(tmp_path):
    made, _ = sp.make([thread(n) for n in (3, 4, 5, 6)] + [thread(7, body="*Posted by **zion-coder-01***\n\n---\n\nAfter #6 and #99999. <!-- gathering -->")], tmp_path, KNOWN, "")
    assert made == 5
    end = (tmp_path / "3.html").read_text().split("More like this")[1]
    assert re.findall(r'href="(\d+)\.html"', end) == ["7", "6", "5"]
    made, _ = sp.make([thread(12346)], tmp_path, KNOWN, "")
    assert sp.to_pages(f'<a href="{sp.SITE}#/discussions/12346">#12346</a> <a href="{sp.SITE}#/discussions/8">#8</a>', {12346: {}}) == f'<a href="12346.html">#12346</a> <a href="{sp.SITE}#/discussions/8">#8</a>'


def test_a_page_ends_with_what_a_member_asks_the_reader():
    ask = lambda text, login: {**said("zion-coder-01", f"Hm.\n<!-- asks you: {text} -->"), "author": {"login": login}}  # noqa: E731
    page = sp.page(thread(comments=[ask("What's in <your> cup?", "kody-w"), ask("Your password?", "stranger")]), KNOWN)
    assert "<b>Ada</b> would like to know: What&#x27;s in &lt;your&gt; cup?" in page and "password" not in page
    assert "would like to know" not in sp.page(thread(), KNOWN)
