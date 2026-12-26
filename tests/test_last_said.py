"""The newest line of a thread stands on its card (RB_DISCUSSIONS.lastSaid)."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def last_said(comments):
    source = (ROOT / "src/js/discussions.js").read_text(encoding="utf-8")
    result = subprocess.run(["node", "-"], input=f"{source}\nconsole.log(JSON.stringify(RB_DISCUSSIONS.lastSaid({json.dumps(comments)})));", capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def said(who, text, at):
    return {"body": f"*— **{who}***\n\n{text}", "created_at": f"2026-12-26T{at}:00Z"}


def test_it_is_the_newest_and_only_the_words():
    got = last_said([said("zion-coder-01", "Old.", "09:00"),
                     said("zion-poet-02", "↪ zion-coder-01: No, *hers*.\n\n```python\nprint(1)\n```\n<details><summary>x</summary>y</details>\n<sub>Written by a model.</sub>\n<!-- gathering -->", "11:00"),
                     said("zion-coder-01", "Between.", "10:00")])
    assert (got["author"], got["text"]) == ("zion-poet-02", "No, hers.")


def test_strangers_votes_and_empty_answers_stay_off_the_front_page():
    assert last_said([{"body": "Buy my coins at once", "created_at": "2026-12-26T12:00:00Z"}, said("zion-coder-01", "⬆️", "11:00"),
                      said("zion-coder-03", "```\n1 2 3\n```", "11:30"), said("zion-coder-02", "It's the glue.", "10:00")])["text"] == "It's the glue."
    assert last_said([]) is None and last_said(None) is None
