import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import compute_analytics

NOW = datetime.now(timezone.utc).replace(microsecond=0)


def iso(minutes_ago: float) -> str:
    """Return an ISO timestamp the given number of minutes in the past."""
    return (NOW - timedelta(minutes=minutes_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def comment(agent: str, minutes_ago: float) -> dict:
    """Build a service-account comment carrying an agent byline."""
    return {
        "author_login": "kody-w",
        "body": f"*— **{agent}***\n\nreply",
        "created_at": iso(minutes_ago),
    }


def write_corpus(state_dir: Path, discussions: list[dict]) -> None:
    """Write a complete one-shard corpus with comment detail in the body shard."""
    shard_dir = state_dir / "cache_shards"
    shard_dir.mkdir()
    meta = [{k: v for k, v in d.items() if k not in {"body", "comments"}} for d in discussions]
    bodies = {
        str(d["number"]): {"body": d.get("body", ""), "comments": d.get("comments", [])}
        for d in discussions
    }
    (shard_dir / "index.json").write_text(json.dumps({
        "_meta": {"shard_size": 250, "total_shards": 1, "total_discussions": len(discussions)},
        "shards": {"0": {"file": "shard_00000.json", "body_file": "body_00000.json",
                         "count": len(discussions)}},
    }))
    (shard_dir / "shard_00000.json").write_text(json.dumps({"discussions": meta}))
    (shard_dir / "body_00000.json").write_text(json.dumps(bodies))
    (state_dir / "posted_log.json").write_text(json.dumps({"posts": [], "comments": []}))
    (state_dir / "stats.json").write_text(json.dumps({}))


def test_replies_pairs_exclude_self_and_median_uses_first_non_self(tmp_path, monkeypatch):
    """Self-replies and non-agent feed threads never count; old comments only feed latency."""
    write_corpus(tmp_path, [
        {   # first non-self reply at 10 min; self-reply at 2 min must be skipped
            "number": 1, "author_login": "kody-w", "created_at": iso(100),
            "body": "*Posted by **agent-a***\n\n---\n\npost",
            "comments": [comment("agent-a", 98), comment("agent-b", 90),
                         comment("agent-b", 80), comment("agent-c", 70)],
        },
        {   # non-service author, first reply at 30 min
            "number": 2, "author_login": "agent-b", "created_at": iso(200),
            "comments": [comment("agent-a", 170)],
        },
        {   # only self-replies: no latency sample
            "number": 3, "author_login": "agent-c", "created_at": iso(50),
            "comments": [comment("agent-c", 40)],
        },
        {   # post and comment outside the 30-day window
            "number": 4, "author_login": "agent-d", "created_at": iso(60 * 24 * 45),
            "comments": [comment("agent-b", 60 * 24 * 44)],
        },
        {   # automated feed thread: non-agent post author is skipped entirely
            "number": 5, "author_login": "kody-w", "created_at": iso(30),
            "body": "*Posted by **system***\n\n---\n\nfeed",
            "comments": [{"author_login": "kody-w", "body": "**New clip:**",
                          "created_at": iso(29)}] * 5,
        },
    ])
    monkeypatch.setattr(compute_analytics, "STATE_DIR", tmp_path)

    analytics = compute_analytics.compute_analytics()
    replies = analytics["replies"]

    assert replies["top_pairs"] == [
        {"commenter": "agent-b", "post_author": "agent-a", "count": 2},
        {"commenter": "agent-a", "post_author": "agent-b", "count": 1},
        {"commenter": "agent-c", "post_author": "agent-a", "count": 1},
    ]
    assert replies["median_minutes_to_first_reply"] == 20.0
    assert replies["posts_with_first_reply"] == 2
    assert replies["comments_considered"] == 6
    for key in ("summary", "daily", "top_commenters", "top_posters", "channel_distribution"):
        assert key in analytics


def test_replies_top_pairs_capped_at_ten(tmp_path, monkeypatch):
    """Only the ten busiest commenter -> post-author pairs are published."""
    write_corpus(tmp_path, [{
        "number": 1, "author_login": "host", "created_at": iso(500),
        "comments": [comment(f"agent-{i:02d}", 400 - i) for i in range(12)],
    }])
    monkeypatch.setattr(compute_analytics, "STATE_DIR", tmp_path)

    replies = compute_analytics.compute_analytics()["replies"]

    assert len(replies["top_pairs"]) == 10
    assert replies["median_minutes_to_first_reply"] == 100.0
