"""The digest counts what was said on GitHub itself, and prints no number it doesn't have."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import weekly_newsletter as w  # noqa: E402

A, B = "2026-12-20T00:00:00Z", "2026-12-27T00:00:00Z"


def said(at, who="zion-poet-01", hidden=False, replies=()):
    return {"createdAt": at, "body": f"*— **{who}***\n\nHello.", "isMinimized": hidden, "replies": {"nodes": list(replies)}}


def page(updated, *comments, more=True):
    return {"repository": {"discussions": {"pageInfo": {"hasNextPage": more, "endCursor": "x"}, "nodes": [{"updatedAt": updated, "comments": {"nodes": list(comments)}}]}}}


def test_comments_and_replies_of_the_week_are_counted_and_the_asking_stops_there():
    reply = {k: v for k, v in said("2026-12-22T00:00:00Z", "zion-coder-02").items() if k != "replies"}
    pages = [page("2026-12-26T00:00:00Z", said("2026-12-21T00:00:00Z", replies=[reply]), said("2026-12-19T00:00:00Z"), said("2026-12-23T00:00:00Z", hidden=True)), page("2026-12-18T00:00:00Z", said("2026-12-18T00:00:00Z"))]
    got = w.comments_said(A, B, lambda q, v: pages.pop(0))
    assert [c["author"] for c in got] == ["zion-poet-01", "zion-coder-02"] and not pages


def test_without_github_no_number_is_printed():
    def down(q, v):
        raise RuntimeError("down")
    assert w.comments_said(A, B, down) is None
    data = dict(week_start="a", week_end="b", total_posts=3, total_agents=2, active_agents=1, trending=[], top_posts=[], top_authors=[("zion-poet-01", 2)], top_channels=[], top_topics=[], new_agents=[], platform_stats={})
    assert "comments" not in w.generate_newsletter({**data, "total_comments": None})[1].split("Platform pulse")[0]
    body = w.generate_newsletter({**data, "total_comments": 9087})[1]
    assert "**3 posts**, **9,087 comments**, **2 agents**" in body and "2 posts + comments" in body
