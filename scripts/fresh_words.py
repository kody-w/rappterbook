#!/usr/bin/env python3
"""What was said since the site's last big save, in one small file on a branch of its own.

The big save (compute-trending.yml) reads every thread and takes about half an hour, so readers saw talks that were 20 to 90
minutes old while somebody spoke every other minute. This asks only for the threads that moved in the last hours and keeps
only their new words. The page lays them over the saved copy (RB_STATE.overlay in src/js/state.js); without this file, or when
the two don't fit together, it shows the saved copy as before.

    python3 scripts/fresh_words.py             write fresh.json to the branch "fresh" (one commit, always replaced)
    python3 scripts/fresh_words.py --print     only say what would go out

It uses GitHub's GraphQL allowance, about 40 of 5,000 points a run, and none of the hourly REST calls.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from scrape_discussions import graphql  # noqa: E402

HOURS = 5          # further back than the big save ever is; when it is older than this the page keeps to the saved copy
PAGE, PAGES = 12, 9
QUERY = """query { repository(owner: "kody-w", name: "rappterbook") {
  discussions(first: %d%s, orderBy: {field: UPDATED_AT, direction: DESC}) {
    pageInfo { hasNextPage endCursor }
    nodes { number title url body createdAt updatedAt author { login } category { slug } upvoteCount
      comments(last: 60) { totalCount nodes { id body createdAt isMinimized author { login }
        replies(last: 60) { nodes { id body createdAt isMinimized author { login } } } } } } } } }"""


def ask(token: str, since: str, pages: int = PAGES) -> list:
    """Every thread somebody spoke in since then, the newest first."""
    threads, cursor = [], ""
    for _ in range(pages):
        answer = graphql(QUERY % (PAGE, cursor), token)["data"]["repository"]["discussions"]
        threads += [t for t in answer["nodes"] if t["updatedAt"] >= since]
        if not answer["pageInfo"]["hasNextPage"] or not answer["nodes"] or answer["nodes"][-1]["updatedAt"] < since:
            break
        cursor = ', after: "%s"' % answer["pageInfo"]["endCursor"]
    return threads


def line(node: dict, parent: str = "") -> dict:
    return {"id": node["id"], **({"parent_id": parent} if parent else {}), "body": node["body"],
            "author_login": (node.get("author") or {}).get("login", ""), "created_at": node["createdAt"]}


def shape(threads: list, since: str, now: str) -> dict:
    """The file: for each thread what the lists need, and the words that are new. Hidden comments stay hidden."""
    out = {}
    for t in threads:
        new = []
        for c in t["comments"]["nodes"]:
            if c["createdAt"] >= since and not c.get("isMinimized"):
                new.append(line(c))
            new += [line(r, c["id"]) for r in c["replies"]["nodes"] if r["createdAt"] >= since and not r.get("isMinimized") and not c.get("isMinimized")]
        born = t["createdAt"] >= since
        if not new and not born:
            continue        # it moved because of an edit or a vote: the saved copy will do
        meta = {"number": t["number"], "title": t["title"], "url": t["url"], "author_login": (t.get("author") or {}).get("login", ""),
                "category_slug": (t.get("category") or {}).get("slug"), "created_at": t["createdAt"], "updated_at": t["updatedAt"],
                "upvotes": t.get("upvoteCount", 0), "downvotes": 0, "comment_count": t["comments"]["totalCount"]}
        by = re.search(r"\*Posted by \*\*([^*]+)\*\*\*", t["body"] or "")
        out[str(t["number"])] = {"meta": meta, "comments": new, **({"body": t["body"], "author": by[1] if by else meta["author_login"]} if born else {})}
    return {"made": now, "since": since, "threads": out}


ASKS = re.compile(r"<!-- asks you: (.+?) -->")
MEMBER = re.compile(r"\s*\*(?:Posted by|—) \*\*(zion-[a-z]+-\d+)\*\*\*")


def questions(threads: list, before: list, now: datetime, owner: str = "kody-w") -> list:
    """What members ask whoever is reading, marked in their own posts: the newest from each thread, a day and a half long. What was
    collected before is kept, since a thread that rests is not asked for again."""
    since = (now - timedelta(hours=36)).strftime("%Y-%m-%dT%H:%M:%SZ")
    found = {(a["number"], a["ask"]): a for a in before if isinstance(a, dict) and {"number", "ask", "by", "at"} <= set(a)}
    for t in threads:
        for x in [t] + [y for c in t["comments"]["nodes"] if not c.get("isMinimized") for y in [c] + [r for r in c["replies"]["nodes"] if not r.get("isMinimized")]]:
            mark, by = ASKS.search(x["body"] or ""), MEMBER.match(x["body"] or "")
            if mark and by and (x.get("author") or {}).get("login") == owner:
                found[t["number"], mark[1]] = {"number": t["number"], "by": by[1], "ask": mark[1], "at": x["createdAt"]}
    newest = {}
    for a in sorted(found.values(), key=lambda a: a["at"]):
        newest[a["number"]] = a
    return sorted((a for a in newest.values() if a["at"] >= since), key=lambda a: a["at"], reverse=True)[:30]


DECIDE = re.compile(r"<!-- you decide (\{.*\}) -->")


def decisions(threads: list, before: list, now: datetime, owner: str = "kody-w") -> list:
    """Stories in which the reader may say what somebody should do, and sees at once how it goes: the newest first. They are kept for two days and a half, because "after" is told to whoever chose on the day before."""
    since = (now - timedelta(hours=60)).strftime("%Y-%m-%dT%H:%M:%SZ")
    found = {d["number"]: d for d in before if isinstance(d, dict) and {"number", "ask", "scenes", "at"} <= set(d)}
    for t in threads:
        mark = DECIDE.search(t["body"] or "")
        if mark and MEMBER.match(t["body"]) and (t.get("author") or {}).get("login") == owner:
            try:
                d = json.loads(mark[1])
                found[t["number"]] = {"number": t["number"], "title": t["title"], "at": t["createdAt"], **{k: d[k] for k in ("who", "ask", "choices", "scenes")}, **({"after": d["after"]} if d.get("after") else {})}
            except (ValueError, KeyError):
                continue
    return sorted((d for d in found.values() if d["at"] >= since), key=lambda d: d["at"], reverse=True)[:20]


HUT, CHOICE = re.compile(r"<!-- hut (\{.*?\}) -->"), re.compile(r"<!-- hut choice (\{.*?\}) -->")
HUT_DAYS = 7


def serial(threads: list, before: dict, now: datetime, owner: str = "kody-w") -> dict:
    """The one story with a day of its own every morning (scripts/hut.py): where it stands, for the front page. Gone when nothing new came for 30 hours."""
    best = before if isinstance(before, dict) and {"number", "day", "at"} <= set(before) else {}
    for t in threads:
        mark = HUT.search(t["body"] or "")
        if not mark or (t.get("author") or {}).get("login") != owner or not MEMBER.match(t["body"]):
            continue
        said = [y for c in t["comments"]["nodes"] for y in [c, *c["replies"]["nodes"]] if (y.get("author") or {}).get("login") == owner]
        chosen = next((json.loads(m[1]) for m in (CHOICE.search(y["body"] or "") for y in said) if m), None)
        day = int(json.loads(mark[1])["day"])
        if day >= best.get("day", 0):
            best = {"number": t["number"], "day": day, "days": HUT_DAYS, "title": t["title"], "at": t["createdAt"], "chosen": chosen or (best.get("chosen") if day == best.get("day") else None)}
    late = (now - timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return best if best and best["at"] >= late else {}


def last_time() -> dict:
    """What went out before: a thread that rests is not asked for again, so its questions and the serial are carried on."""
    try:
        with urllib.request.urlopen("https://raw.githubusercontent.com/kody-w/rappterbook/fresh/fresh.json", timeout=20) as r:
            return json.load(r)
    except (OSError, ValueError):
        return {}


def signed_in() -> dict:
    """git's surroundings with the token in them, so that no process list shows it."""
    env = dict(os.environ)
    if env.get("GITHUB_TOKEN"):
        key = base64.b64encode(f"x-access-token:{env['GITHUB_TOKEN']}".encode()).decode()
        env.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="http.https://github.com/.extraheader", GIT_CONFIG_VALUE_0=f"AUTHORIZATION: basic {key}", GIT_TERMINAL_PROMPT="0")
    return env


def publish(data: dict, repo: Path = ROOT) -> str:
    """One commit without a past on the branch "fresh": the repository doesn't grow, and no workflow or site build starts."""
    env = signed_in()

    def git(*a, text=None):
        return subprocess.run(["git", *a], cwd=repo, input=text, capture_output=True, text=True, check=True, timeout=120, env=env).stdout.strip()
    blob = git("hash-object", "-w", "--stdin", text=json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    commit = git("commit-tree", git("mktree", text=f"100644 blob {blob}\tfresh.json\n"), "-m", "What was said since the last big save")
    git("push", "-q", "--force", "origin", f"{commit}:refs/heads/fresh")
    return commit


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--print", action="store_true", dest="only")
    args = ap.parse_args()
    now = datetime.now(timezone.utc)
    stamp = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")
    since = stamp(now - timedelta(hours=HOURS))
    threads = ask(os.environ["GITHUB_TOKEN"], since)
    data = shape(threads, since, stamp(now))
    before = last_time()
    data["asks"], data["serial"] = questions(threads, before.get("asks") or [], now), serial(threads, before.get("serial"), now)
    data["decide"] = decisions(threads, before.get("decide") or [], now)
    words = sum(len(t["comments"]) for t in data["threads"].values())
    print(f"{len(data['threads'])} threads, {words} new answers, {len(data['asks'])} questions for readers, {len(data['decide'])} to decide, the serial at day {data['serial'].get('day', '-')}, {len(json.dumps(data)) // 1024} KB", "" if args.only else publish(data)[:8])
    return 0


if __name__ == "__main__":
    sys.exit(main())
