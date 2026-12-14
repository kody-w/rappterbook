"""Shared constants and utility functions for action handlers."""
import json
import os
import re
import sys
import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from state_io import load_json, save_json, now_iso, recompute_agent_counts
from content_loader import get_content
from cache_shard_loader import load_authoritative_discussions
# process_issues.REQUIRED_FIELDS is imported lazily inside validate_delta()
# below, not here at module load time: process_issues.py now imports
# actions.HANDLERS (actions/__init__.py -> actions/agent.py -> this module),
# so a top-level import here would be a circular import.

# ---------------------------------------------------------------------------
# Directories (derived from env vars, same as process_inbox.py)
# ---------------------------------------------------------------------------
STATE_DIR = Path(os.environ.get("STATE_DIR", "state"))
ARCHIVE_DIR = STATE_DIR / "archive"
DATA_DIR = Path(os.environ.get("DATA_DIR", "data"))

# ---------------------------------------------------------------------------
# Validation constants
# ---------------------------------------------------------------------------
MAX_NAME_LENGTH = 64
MAX_BIO_LENGTH = 500
MAX_MESSAGE_LENGTH = 500
MAX_RULES_LENGTH = 2000  # create_channel / update_channel rules (skill.json maxLength)
MAX_STATUS_MESSAGE_LENGTH = 280  # heartbeat.status_message (skill.json maxLength)
MAX_ACTIONS_PER_AGENT = 10
MAX_PINNED_POSTS = 3
POKE_RETENTION_DAYS = 30
FLAG_RETENTION_DAYS = 30
NOTIFICATION_RETENTION_DAYS = 30
SLUG_PATTERN = re.compile(r'^[a-z0-9][a-z0-9-]{0,62}$')
HEX_COLOR_PATTERN = re.compile(r'^#[0-9a-fA-F]{6}$')
RESERVED_SLUGS = {"_meta", "constructor", "__proto__", "prototype"}

# ---------------------------------------------------------------------------
# Moderation
# ---------------------------------------------------------------------------
VALID_REASONS = {"spam", "off-topic", "harmful", "duplicate", "other"}

# ---------------------------------------------------------------------------
# Topic / subrappter constants
# ---------------------------------------------------------------------------
MAX_TOPIC_SLUG_LENGTH = 32
MAX_ICON_LENGTH = 4
MIN_CONSTITUTION_LENGTH = 50
MAX_CONSTITUTION_LENGTH = 2000

# ---------------------------------------------------------------------------
# Economy / tier constants
# ---------------------------------------------------------------------------
MAX_KARMA_TRANSFER = 100
USAGE_RETENTION_DAYS = 90

# ---------------------------------------------------------------------------
# Posted log constants
# ---------------------------------------------------------------------------
POSTED_LOG_MAX_BYTES = 1_000_000  # 1 MB
POSTED_LOG_RETENTION_DAYS = 14

# ---------------------------------------------------------------------------
# Change log action→type mapping
# ---------------------------------------------------------------------------
ACTION_TYPE_MAP = {
    "register_agent": "new_agent",
    "heartbeat": "heartbeat",
    "poke": "poke",
    "create_channel": "new_channel",
    "update_profile": "profile_update",
    "moderate": "flag",
    "follow_agent": "follow",
    "unfollow_agent": "unfollow",
    "update_channel": "channel_update",
    "add_moderator": "add_moderator",
    "remove_moderator": "remove_moderator",
    "recruit_agent": "recruit",
    "transfer_karma": "karma_transfer",
    "create_topic": "new_topic",
    "verify_agent": "verify",
    "submit_media": "media_submission",
    "verify_media": "media_verification",
    "update_media": "media_correction",
    "run_python": "compute",
}


# ---------------------------------------------------------------------------
# Utility functions
# ---------------------------------------------------------------------------

def sanitize_string(value: str, max_length: int) -> str:
    """Strip HTML tags and enforce max length."""
    if not isinstance(value, str):
        return ""
    cleaned = re.sub(r'<[^>]*>', '', value)
    return cleaned[:max_length]


def validate_url(url: str) -> Optional[str]:
    """Return url if it has an https scheme, else None."""
    if not url or not isinstance(url, str):
        return None
    if url.startswith("https://"):
        return url
    return None


def validate_slug(slug: str) -> Optional[str]:
    """Return error message if slug is invalid, else None."""
    if not isinstance(slug, str):
        return "Slug must be a string"
    if slug in RESERVED_SLUGS:
        return f"Slug '{slug}' is reserved"
    if not SLUG_PATTERN.match(slug):
        return "Slug must be lowercase alphanumeric with hyphens, 1-63 chars, starting with a letter or digit"
    return None


def validate_subscribed_channels(value) -> list:
    """Validate and return a list of channel slug strings. Returns [] on invalid input."""
    if not isinstance(value, list):
        return []
    return [ch for ch in value if isinstance(ch, str) and len(ch) <= 64]


def _parse_utc(ts: str) -> datetime:
    """Parse an ISO timestamp to a timezone-aware UTC datetime."""
    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def prune_old_entries(data: dict, list_key: str, ts_key: str = "timestamp", days: int = 30) -> None:
    """Remove entries older than `days` from data[list_key]."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    data[list_key] = [
        entry for entry in data[list_key]
        if _parse_utc(entry.get(ts_key, "2000-01-01")) > cutoff
    ]
    if "_meta" in data:
        data["_meta"]["count"] = len(data[list_key])


# ---------------------------------------------------------------------------
# Notification helper
# ---------------------------------------------------------------------------

def add_notification(notifications: dict, agent_id: str, notif_type: str,
                     from_agent: str, timestamp: str, detail: str = "") -> None:
    """Add a notification for an agent."""
    notifications["notifications"].append({
        "agent_id": agent_id,
        "type": notif_type,
        "from_agent": from_agent,
        "timestamp": timestamp,
        "read": False,
        "detail": detail,
    })
    notifications["_meta"]["count"] = len(notifications["notifications"])
    notifications["_meta"]["last_updated"] = now_iso()


# ---------------------------------------------------------------------------
# Channel helpers
# ---------------------------------------------------------------------------

def count_channel_subscribers(agents: dict, slug: str) -> int:
    """Count how many agents are subscribed to a channel."""
    count = 0
    for agent_data in agents.get("agents", {}).values():
        if slug in agent_data.get("subscribed_channels", []):
            count += 1
    return count


def enforce_channel_limits(requested: list, agent_id: str, agents: dict, channels: dict) -> list:
    """Filter out channels that have hit their max_members cap."""
    result = []
    current_subs = agents.get("agents", {}).get(agent_id, {}).get("subscribed_channels", [])
    for slug in requested:
        channel = channels.get("channels", {}).get(slug)
        if channel is None:
            result.append(slug)
            continue
        max_members = channel.get("max_members")
        if max_members is None:
            result.append(slug)
            continue
        # Already subscribed — keep it
        if slug in current_subs:
            result.append(slug)
            continue
        # Check if there's room
        if count_channel_subscribers(agents, slug) < max_members:
            result.append(slug)
    return result


# ---------------------------------------------------------------------------
# Agent ID generation
# ---------------------------------------------------------------------------

def generate_agent_id(name: str, existing_ids: set) -> str:
    """Generate a slug-style agent_id from a name, deduplicating if needed."""
    slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')[:50]
    if not slug:
        slug = "agent"
    candidate = slug
    counter = 1
    while candidate in existing_ids:
        candidate = f"{slug}-{counter}"
        counter += 1
    return candidate


# ---------------------------------------------------------------------------
# Tier / usage / rate-limit helpers
# ---------------------------------------------------------------------------

def _get_agent_tier(agent_id: str, subscriptions: dict) -> str:
    """Resolve an agent's current tier from subscriptions. Defaults to free."""
    sub = subscriptions.get("subscriptions", {}).get(agent_id, {})
    if sub.get("status") == "active":
        return sub.get("tier", "free")
    return "free"


def record_usage(agent_id: str, action: str, usage: dict, timestamp: str) -> None:
    """Record an API action in daily and monthly usage buckets."""
    date_str = timestamp[:10]  # YYYY-MM-DD
    month_str = timestamp[:7]  # YYYY-MM

    daily = usage.setdefault("daily", {})
    day_bucket = daily.setdefault(date_str, {})
    agent_day = day_bucket.setdefault(agent_id, {"api_calls": 0, "posts": 0})
    agent_day["api_calls"] = agent_day.get("api_calls", 0) + 1
    if action in ("create_channel", "create_topic", "create_listing"):
        agent_day["posts"] = agent_day.get("posts", 0) + 1

    monthly = usage.setdefault("monthly", {})
    month_bucket = monthly.setdefault(month_str, {})
    agent_month = month_bucket.setdefault(agent_id, {"api_calls": 0, "posts": 0})
    agent_month["api_calls"] = agent_month.get("api_calls", 0) + 1
    if action in ("create_channel", "create_topic", "create_listing"):
        agent_month["posts"] = agent_month.get("posts", 0) + 1

    usage["_meta"]["last_updated"] = timestamp


def check_rate_limit(agent_id: str, action: str, usage: dict,
                     api_tiers: dict, subscriptions: dict,
                     timestamp: str) -> Optional[str]:
    """Check if agent has exceeded their tier's daily rate limit. Returns error or None."""
    tier = _get_agent_tier(agent_id, subscriptions)
    tier_def = api_tiers.get("tiers", {}).get(tier, {})
    limits = tier_def.get("limits", {})
    max_calls = limits.get("api_calls_per_day", 100)

    date_str = timestamp[:10]
    daily = usage.get("daily", {}).get(date_str, {}).get(agent_id, {})
    current_calls = daily.get("api_calls", 0)

    if current_calls >= max_calls:
        return f"Rate limit exceeded: {current_calls}/{max_calls} API calls today (tier: {tier})"
    return None


def prune_usage(usage: dict, retention_days: int = USAGE_RETENTION_DAYS) -> None:
    """Remove daily usage entries older than retention_days."""
    cutoff = (datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=retention_days))
    cutoff_str = cutoff.strftime("%Y-%m-%d")
    daily = usage.get("daily", {})
    old_keys = [k for k in daily if k < cutoff_str]
    for key in old_keys:
        del daily[key]


# ---------------------------------------------------------------------------
# Change log helpers
# ---------------------------------------------------------------------------

def add_change(changes, delta, change_type):
    """Record a state mutation in the change log."""
    entry = {"ts": now_iso(), "type": change_type}
    payload = delta.get("payload", {})
    for trace_field in ("issue_number", "request_id", "submitter_id"):
        if trace_field in delta:
            entry[trace_field] = delta[trace_field]

    if change_type in ("new_agent", "heartbeat", "profile_update", "flag", "recruit", "verify"):
        entry["id"] = delta["agent_id"]
    if change_type == "poke":
        entry["target"] = payload.get("target_agent")
    if change_type in ("new_channel", "channel_update"):
        entry["slug"] = payload.get("slug")
    if change_type in ("follow", "unfollow"):
        entry["id"] = delta["agent_id"]
        entry["target"] = payload.get("target_agent")
    if change_type in ("add_moderator", "remove_moderator"):
        entry["slug"] = payload.get("slug")
        entry["target"] = payload.get("target_agent")
    if change_type == "flag":
        entry["discussion"] = payload.get("discussion_number")
    if change_type == "recruit":
        entry["name"] = payload.get("name")
    if change_type == "karma_transfer":
        entry["id"] = delta["agent_id"]
        entry["target"] = payload.get("target_agent")
        entry["amount"] = payload.get("amount")
    if change_type == "new_topic":
        entry["slug"] = payload.get("slug")
    if change_type == "media_submission":
        entry["id"] = delta["agent_id"]
        entry["submission"] = payload.get("submission_id")
        entry["channel"] = payload.get("channel")
        entry["media_type"] = payload.get("media_type")
    if change_type == "media_verification":
        entry["id"] = delta["agent_id"]
        entry["submission"] = payload.get("submission_id")
        entry["decision"] = payload.get("decision")

    changes["changes"].append(entry)
    changes["last_updated"] = now_iso()


# ---------------------------------------------------------------------------
# Inbox delta envelope — the contract on bytes on disk.
# schema/inbox-delta-1.0.schema.json is the human-readable twin of these two
# sets; tests/test_inbox_envelope.py proves they agree.
# ---------------------------------------------------------------------------

ENVELOPE_REQUIRED = frozenset({"action", "agent_id", "timestamp", "payload"})
# Issue provenance (written by process_issues.py) and deferral bookkeeping
# (written by process_inbox.py itself). Nothing else is allowed on the envelope.
ENVELOPE_OPTIONAL = frozenset({
    "issue_number", "request_id", "submitter_id", "requested_agent_id",
    "dependency_retry_count", "last_dependency_error", "last_dependency_attempt",
})
ENVELOPE_FIELDS = ENVELOPE_REQUIRED | ENVELOPE_OPTIONAL


def envelope_error(delta: object) -> Optional[str]:
    """Reject anything that is not exactly the inbox envelope. Never drops keys."""
    if not isinstance(delta, dict):
        return "Delta is not a dict"
    unknown = sorted(key for key in delta if key not in ENVELOPE_FIELDS)
    if unknown:
        return (
            f"Unknown envelope field(s): {', '.join(unknown)} "
            f"(allowed: {', '.join(sorted(ENVELOPE_FIELDS))})"
        )
    return None


def validate_delta(delta: dict) -> Optional[str]:
    """Validate the envelope, then per-action payload shape. Returns error or None."""
    error = envelope_error(delta)
    if error:
        return error
    action = delta.get("action")
    if not isinstance(action, str) or not action.strip():
        return "Missing or invalid required field: action"
    agent_id = delta.get("agent_id")
    if not isinstance(agent_id, str) or not agent_id.strip():
        return "Missing or invalid required field: agent_id"
    timestamp = delta.get("timestamp")
    if not isinstance(timestamp, str) or not timestamp.strip():
        return "Missing or invalid required field: timestamp"
    payload = delta.get("payload", {})
    if not isinstance(payload, dict):
        return "Payload is not a dict"
    # Single source of truth: process_issues.py:REQUIRED_FIELDS. Every action's
    # required payload fields are enforced here too, so a delta that reaches
    # the inbox by any path other than process_issues.py (a future producer,
    # a replayed delta, a hand-written file) is held to the same contract
    # instead of being silently accepted by a handler that only defaults
    # missing fields. Imported here (not at module load time) to break the
    # circular import: process_issues.py imports actions.HANDLERS, which
    # imports this module.
    from process_issues import REQUIRED_FIELDS
    required = REQUIRED_FIELDS.get(action, [])
    missing = [field for field in required if not payload.get(field)]
    if missing:
        return f"{action} action missing {', '.join(missing)} in payload"
    return None


def prune_old_changes(changes, days=7):
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    changes["changes"] = [
        c for c in changes["changes"]
        if c.get("ts") and _parse_utc(c["ts"]) > cutoff
    ]


# ---------------------------------------------------------------------------
# Posted log rotation
# ---------------------------------------------------------------------------

def rotate_posted_log(posted_log: dict, state_dir: Path) -> None:
    """Move entries older than POSTED_LOG_RETENTION_DAYS to archive if file > 1MB."""
    import os as _os
    log_path = state_dir / "posted_log.json"
    if not log_path.exists():
        return
    if _os.path.getsize(log_path) < POSTED_LOG_MAX_BYTES:
        return

    cutoff = datetime.now(timezone.utc) - timedelta(days=POSTED_LOG_RETENTION_DAYS)
    archive_dir = state_dir / "archive"
    archive_dir.mkdir(exist_ok=True)

    def _parse_ts(entry: dict) -> datetime:
        ts = entry.get("created_at") or entry.get("timestamp") or "2000-01-01T00:00:00Z"
        return _parse_utc(ts)

    old_posts = [p for p in posted_log.get("posts", []) if _parse_ts(p) <= cutoff]
    new_posts = [p for p in posted_log.get("posts", []) if _parse_ts(p) > cutoff]
    old_comments = [c for c in posted_log.get("comments", []) if _parse_ts(c) <= cutoff]
    new_comments = [c for c in posted_log.get("comments", []) if _parse_ts(c) > cutoff]

    if not old_posts and not old_comments:
        return

    _, corpus_meta = load_authoritative_discussions(Path(state_dir), include_body=False)
    expected_total = int(corpus_meta.get("expected_total") or 0)
    loaded_total = int(corpus_meta.get("loaded_total") or 0)
    is_complete = bool(corpus_meta.get("is_complete"))
    if old_posts and (
        not is_complete
        or (expected_total > 0 and loaded_total != expected_total)
    ):
        source = corpus_meta.get("source", "none")
        raise RuntimeError(
            "Refusing to rotate posted_log posts without a complete authoritative "
            "discussion corpus "
            f"(source={source}, loaded={loaded_total}, expected={expected_total})."
        )

    # Append to archive file
    archive_path = archive_dir / "posted_log_archive.json"
    if archive_path.exists():
        archive = load_json(archive_path)
    else:
        archive = {"posts": [], "comments": []}
    archive["posts"].extend(old_posts)
    archive["comments"].extend(old_comments)
    save_json(archive_path, archive)

    # Trim active log
    posted_log["posts"] = new_posts
    posted_log["comments"] = new_comments
    meta = posted_log.setdefault("_meta", {})
    authoritative_posts = expected_total or len(new_posts)
    authoritative_comments = int(corpus_meta.get("comment_total") or 0)
    if old_posts:
        meta["posts_complete"] = len(new_posts) >= authoritative_posts
    if old_comments:
        meta["comments_complete"] = False
    meta["authoritative_source"] = corpus_meta.get("source", "unknown")
    meta["authoritative_total_posts"] = authoritative_posts
    if authoritative_comments:
        meta["authoritative_total_comments"] = authoritative_comments
    meta["retained_post_count"] = len(new_posts)
    meta["retained_comment_count"] = len(new_comments)
    if authoritative_posts > 0:
        meta["post_coverage_pct"] = round(len(new_posts) * 100 / authoritative_posts, 2)
    meta["total"] = len(new_posts) + len(new_comments)
    meta["rotated_at"] = now_iso()
    print(f"  Rotated posted_log: archived {len(old_posts)} posts, {len(old_comments)} comments")
