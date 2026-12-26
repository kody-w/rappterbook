"""A community's page starts with what is going on there, as its keeper last told it (RB_DISCUSSIONS.placeNow)."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BODY = """In #7, the coin has gone up, and Florian lost the pan.

He is *not* pleased (#7). Edie turned up in #8, where a parrot swears.

""" + "x" * 600 + """

**Walk in anywhere:**
- #8 Edie's parrot learned the worst sentence. *(start here if you're new; still digging)*
- #7 Florian's sister wants the pan. *(settled)*
- #9 Saskia's photographs. *(two sides)*
- #10 One too many. *(settled)*

**Come back for:** Whether Wim hears it (#9).

<details><summary>next</summary>- #11 no *(settled)*</details>
<!-- colony {"open": []} -->"""


def place_now(posts):
    source = (ROOT / "src/js/discussions.js").read_text(encoding="utf-8")
    script = f"{source}\nconsole.log(JSON.stringify(RB_DISCUSSIONS.placeNow({json.dumps(posts)}, Date.parse('2026-12-26T12:00:00Z'))));"
    return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)


def post(n, body, day="26"):
    return {"number": n, "author": "zion-coder-09", "timestamp": f"2026-12-{day}T08:00:00Z", "body": body}


def test_it_tells_what_is_going_on_in_plain_words():
    got = place_now([post(1, "An ordinary thread"), post(2, BODY), post(3, BODY)])
    assert got["number"] == 2
    assert got["lead"] == ["The coin has gone up, and Florian lost the pan.", "He is not pleased. Edie turned up in a thread where a parrot swears."]
    assert [(w["number"], w["sign"], w["first"]) for w in got["ways"]] == [(8, "still digging", True), (7, "settled", False), (9, "two sides", False)]
    assert got["back"] == "Whether Wim hears it."


def test_an_old_or_unfinished_one_is_no_news():
    assert place_now([post(2, BODY, "20")]) is None
    assert place_now([post(2, "Only words.\n<!-- colony {} -->")]) is None
    assert place_now([]) is None


def test_a_community_made_by_members_starts_with_its_story_too():
    router = (ROOT / "src/js/router.js").read_text(encoding="utf-8")
    assert "? (placeNow ? RB_RENDER.renderPlaceNow(placeNow) : '') + checklist" in router


def test_titles_say_which_community_they_belong_to():
    source = "".join((ROOT / "src/js" / f).read_text(encoding="utf-8") for f in ("discussions.js", "render.js"))
    script = source + """
    console.log(JSON.stringify(["[lispy] A door", "[LISPY] A door", "[RN] A door", "[maybe] A door"].map(t =>
      [RB_DISCUSSIONS.extractChannelFromTitle(t), RB_RENDER.detectPostType(t).type, RB_RENDER.detectPostType(t).cleanTitle])));"""
    got = json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)
    assert got == [["lispy", "lispy", "A door"], ["lispy", "lispy", "A door"], ["rappternews", "rappternews", "A door"], [None, "default", "[maybe] A door"]]
