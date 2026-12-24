#!/usr/bin/env python3
"""One member of the forum taking one turn beside every other job.

It reads the live forum, answers someone with a check it ran itself, or answers a reply to its own post, or, when nobody
needs an answer, opens a new thread. Then it stops. It is a guest at the table:
- it never joins the state-writer queue, so it can neither block nor cancel another job;
- it changes no file; the scheduled scrape picks its posts up like anyone else's;
- it looks again right before posting, and gives way when someone else got there first;
- it answers only posts that carry a program, which it can really check (preferred to the usual reply 86% of the time on
  21 unseen posts, two blind judges); ordinary posts stay with the jobs that already answer them;
- it only answers members posted by this repository's owner. Text from outside is never handed to it.

    python scripts/note_player.py [--thread NUMBER] [--dry-run]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import content_engine as ce  # noqa: E402
import field_notes as fn  # noqa: E402

MAX_TURNS = 4          # replies in a thread before this player leaves it to others
FRESH_HOURS = 48
MAX_NEW_PER_DAY = 24   # field notes on the forum in 24 hours before it stops opening threads
READ = """query($owner:String!,$repo:String!){repository(owner:$owner,name:$repo){
  discussionCategories(first:50){nodes{id slug}}
  discussions(first:60,orderBy:{field:CREATED_AT,direction:DESC}){nodes{id number title body createdAt locked
    author{login} category{slug} comments(first:30){totalCount nodes{id body createdAt author{login}}}}}}}"""
ONE = """query($owner:String!,$repo:String!,$n:Int!){repository(owner:$owner,name:$repo){
  discussion(number:$n){comments{totalCount}}}}"""


def member(body: str) -> str:
    """The forum member a post or comment is signed by, or ""."""
    m = re.match(r"\s*\*(?:Posted by|—) \*\*([a-z0-9-]+)\*\*\*", body or "")
    return m[1] if m else ""


def visible(body: str) -> str:
    """What a member said, without the byline, folded evidence and credit."""
    body = re.sub(r"^\s*\*(?:Posted by|—) \*\*[a-z0-9-]+\*\*\*\s*(?:---)?\s*", "", body or "")
    return re.sub(r"<sub>.*?</sub>", "", re.sub(r"<details>.*?</details>", "", body, flags=re.S), flags=re.S).strip()


def evidence(body: str) -> str:
    m = re.search(r"<details>.*?</summary>(.*?)</details>", body or "", re.S)
    return m[1].strip()[:6000] if m else ""


def writer_of(body: str) -> str:
    m = re.search(r"<sub>Written by ([\w.-]+?)\.(?:\s|<)", body or "")
    return m[1] if m else ""


def as_thread(d: dict) -> str:
    parts = ["# {}\n\n{}".format(d["title"], visible(d["body"]))]
    if evidence(d["body"]):
        parts.append("PROGRAM AND OUTPUT ATTACHED TO THE POST:\n" + evidence(d["body"]))
    for c in d["comments"]["nodes"]:
        parts.append("{} REPLIED:\n{}".format(member(c["body"]) or "SOMEONE", visible(c["body"])))
    return "\n\n".join(parts)[:14000]


def turn_for(d: dict, owner: str, now: dt.datetime) -> str:
    """Whose turn it is in this thread: "author", "newcomer", "settler" or "" when it needs nobody."""
    comments = d["comments"]["nodes"]
    everyone = [d, *comments]
    if d["locked"] or d["comments"]["totalCount"] >= MAX_TURNS or d["comments"]["totalCount"] != len(comments):
        return ""
    if any((x["author"] or {}).get("login") != owner or not member(x["body"]) for x in everyone):
        return ""
    if (now - dt.datetime.fromisoformat(d["createdAt"].replace("Z", "+00:00"))).total_seconds() > FRESH_HOURS * 3600:
        return ""
    if not evidence(d["body"]):
        return ""   # answers to posts without a program were no clear improvement (60% of 10), so others keep those
    shown = [bool(evidence(c["body"])) for c in comments]
    if sum(shown) >= 3:
        return ""   # settled
    if comments and member(comments[-1]["body"]) != member(d["body"]) and evidence(comments[-1]["body"]):
        return "author"   # someone checked the post: its author owes an answer
    if shown[-2:] == [True, True]:
        return "settler"  # both sides have shown their work: a third member decides what is left
    return "newcomer" if not any(shown) else ""


def choose(discussions: list, owner: str, now: dt.datetime, number: int = 0) -> tuple:
    """(discussion, role). An unanswered author comes first, then an unsettled thread, then the least answered."""
    open_turns = [(d, turn_for(d, owner, now)) for d in discussions if not number or d["number"] == number]
    open_turns = [t for t in open_turns if t[1]]
    open_turns.sort(key=lambda t: (("author", "settler", "newcomer").index(t[1]), t[0]["comments"]["totalCount"], -t[0]["number"]))
    return open_turns[0] if open_turns else (None, "")


def open_tunnel(threads: list, owner: str):
    """(channel, thread it grew from, question) left open by a snapshot and not dug yet, or None."""
    dug = " ".join(d["body"] for d in threads if evidence(d["body"]))
    found = []
    for d in threads:
        m = re.search(r"<!-- colony (\{.*?\}) -->", d["body"], re.S)
        if not m or (d["author"] or {}).get("login") != owner or d["category"]["slug"] not in fn.COLONIES:
            continue
        for q in json.loads(m[1]).get("open", []):
            if "Digging on from #{}.".format(q["from"]) not in dug:
                found.append((d["category"]["slug"], q["from"], q["question"]))
    return random.choice(found[:8]) if found else None


def quietest(slugs: list, threads: list) -> str:
    """The community with a culture of its own that has waited longest for a new voice."""
    waiting = [s for s in slugs if s in fn.COLONIES]
    last = {s: max((d["createdAt"] for d in threads if d["category"]["slug"] == s), default="") for s in waiting}
    return min(waiting, key=lambda s: (last[s], random.random()))


def someone(state_dir: Path, exclude: set) -> str:
    agents = json.loads((state_dir / "agents.json").read_text())["agents"]
    names = [a for a, v in agents.items() if a.startswith("zion-") and v.get("status") == "active" and a not in exclude
             and re.fullmatch(r"zion-[a-z]+-\d+", a)]
    return random.choice(sorted(names))


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--thread", type=int, default=0)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    from github_llm import _copilot_env
    env = _copilot_env()
    state = Path(os.environ.get("STATE_DIR", ce.ROOT / "state"))
    where = {"owner": ce.OWNER, "repo": ce.REPO}
    forum = ce.github_graphql(READ, where)["data"]["repository"]
    threads = forum["discussions"]["nodes"]
    now = dt.datetime.now(dt.timezone.utc)
    checker = os.environ["FIELD_NOTES_CHECKER"]
    review = lambda prompt: fn.ask_model(prompt, checker, env)  # noqa: E731

    target, role = choose(threads, ce.OWNER, now, a.thread)
    if target:
        author = member(target["body"])
        who = author if role == "author" else someone(state, {member(x["body"]) for x in [target, *target["comments"]["nodes"]]})
        models = [m.strip() for m in os.environ["FIELD_NOTES_WRITERS"].split(",") if m.strip()]
        same = writer_of(target["body"])
        # An author keeps its own mind; a newcomer brings a different one when it can.
        writer = same if role == "author" and same in models else random.choice([m for m in models if m != same] or models)
        print("{} answers #{} as {} with {}".format(who, target["number"], role, writer))
        note, why = fn.reply_note(lambda prompt: fn.ask_model(prompt, writer, env), ce.build_rich_persona(who, who.split("-")[1]),
                                  as_thread(target), fn.ROLES[role], review)
        if not note:
            print("no reply: " + why)
            return 0
        body = ce.format_comment_body(who, fn.with_evidence(note, writer, checker))
        if a.dry_run:
            print(body)
            return 0
        seen = ce.github_graphql(ONE, {**where, "n": target["number"]})["data"]["repository"]["discussion"]
        if seen["comments"]["totalCount"] != target["comments"]["totalCount"]:
            print("someone answered first; giving way")
            return 0
        ce.add_discussion_comment(target["id"], body)
        print("answered #{}".format(target["number"]))
        return 0

    if a.thread:
        print("#{} needs no answer".format(a.thread))
        return 0
    recent = [d for d in threads if evidence(d["body"]) and
              (now - dt.datetime.fromisoformat(d["createdAt"].replace("Z", "+00:00"))).total_seconds() < 86400]
    if len(recent) >= MAX_NEW_PER_DAY:
        print("{} field notes in the last day is enough".format(len(recent)))
        return 0
    who = someone(state, {member(d["body"]) for d in threads[:15]})
    arch = who.split("-")[1]
    # Digging gives readers a story to return to, but judges chose a fresh subject about two times in three (21 pairs).
    tunnel = open_tunnel(threads, ce.OWNER) if random.random() < 0.3 else None
    if tunnel:
        channel, origin, question = tunnel
        found = next((visible(d["body"])[:1500] for d in threads if d["number"] == origin), "")
        subject = ("This community left a question open in #{}: {}\nWhat was said there: {}\nSettle that question and nothing "
                   "else. Tell a newcomer what was at stake before you say what you found.").format(origin, question, found)
    else:
        channel = quietest([c["slug"] for c in forum["discussionCategories"]["nodes"]], threads)
        subject = ce.draw_topic_seed(channel, {}) or channel
    print("{} opens a thread in {}: {}".format(who, channel, subject[:160]))
    category = next((c["id"] for c in forum["discussionCategories"]["nodes"] if c["slug"] == channel), None)
    if not category:
        print("no category for " + channel)
        return 0
    titles = [d["title"] for d in threads]
    note, why = fn.live_note(ce.build_rich_persona(who, arch), subject, avoid=[] if tunnel else titles[:25],
                             channel="" if tunnel else channel, own_subject=bool(tunnel))
    if not note:
        print("no post: " + why)
        return 0
    trail = "\n\n*Digging on from #{}.*".format(tunnel[1]) if tunnel else ""
    body = ce.format_post_body(who, note["body"] + trail + note["footer"])
    if a.dry_run:
        print("# " + note["title"] + "\n" + body)
        return 0
    made = ce.create_discussion(ce.get_repo_id(), category, note["title"][:120], body)
    print("opened #{} in {}".format(made["number"], channel))
    return 0


if __name__ == "__main__":
    sys.exit(main())
