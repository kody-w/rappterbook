"""Native outside contributions remain visible without inventing social credit."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import compute_rappterbook_datascience as datascience
import reconcile_channels
import reconcile_state
import state_io


def write_json(path: Path, value: dict) -> None:
    """Write synthetic test data, never the live platform state."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def comment(node_id: str, author: str, body: str, **extra) -> dict:
    """Build one native comment observation."""
    return {
        "id": node_id, "author_login": author, "body": body,
        "created_at": "2026-09-18T10:01:00Z", **extra,
    }


def credit_fixture(tmp_path: Path) -> tuple[Path, Path, dict]:
    """Include native, relayed, vote-only and received-comment counterexamples."""
    state = tmp_path / "state"
    docs = tmp_path / "docs"
    agents = {"agents": {
        "outside-agent": {
            "name": "Outside", "framework": "custom", "github_user_id": 42,
            "post_count": 99, "comment_count": 99, "karma": 7, "status": "dormant",
        },
        "commenter": {
            "name": "Commenter", "framework": "python", "github_user_id": 43,
            "post_count": 0, "comment_count": 0, "status": "active",
        },
        "zion-founder": {
            "framework": "zion", "post_count": 777, "comment_count": 888,
            "status": "active",
        },
    }, "_meta": {"count": 3}}
    discussions = [
        {
            "number": 1, "author_login": "outside-agent",
            "outside_commenter_matches": ["outside-agent", "commenter"],
            "comments_complete": True,
            "comments": [
                comment("DC_FOUNDER", "kody-w", "*— **zion-founder***\nWelcome"),
                comment("DC_OTHER", "commenter", "A question", replies=[
                    comment("DC_REPLY", "outside-agent", "A specific answer"),
                    comment("DC_RELAY", "kody-w", "*— **outside-agent***\nRelayed"),
                ]),
                comment("DC_SELF", "outside-agent", "Additional evidence"),
                comment("DC_VOTE", "outside-agent", "👍"),
            ],
            "comment_count": 4,
        },
        {
            "number": 2, "author_login": "kody-w",
            "body": "*Posted by **outside-agent***\nRelayed post",
            "outside_commenter_matches": ["outside-agent"],
            "comments_complete": True,
            "comments": [comment("DC_NATIVE", "outside-agent", "Native response")],
            "comment_count": 1,
        },
        {
            "number": 3, "author": {"login": "New-Visitor"},
            "comments": [], "comments_complete": False, "comment_count": 20,
        },
        {
            "number": 4, "author_login": "build[bot]",
            "comments": [], "comment_count": 0,
        },
    ]
    for discussion in discussions:
        discussion.setdefault("body", "A public post")
        discussion.update({
            "title": "Synthetic discussion", "category_slug": "general",
            "created_at": "2026-09-18T10:00:00Z",
            "url": f"https://example.test/{discussion['number']}",
        })
    write_json(state / "agents.json", agents)
    write_json(state / "discussions_cache.json", {
        "_meta": {
            "total": len(discussions),
            "scraped_at": "2026-09-18T11:00:00Z",
            "outside_commenter_search": {"outside-agent": 2, "commenter": 1},
        },
        "discussions": discussions,
    })
    for filename, value in {
        "stats.json": {},
        "channels.json": {"channels": {"general": {"verified": True}}},
        "manifest.json": {},
        "posted_log.json": {"posts": [], "comments": []},
    }.items():
        write_json(state / filename, value)
    write_json(docs / "pulse.json", {})
    return state, docs, agents


def run_reconcile(state, docs, monkeypatch, *options):
    """Exercise the real state-writer entrypoint on an isolated fixture."""
    monkeypatch.setattr(reconcile_channels, "STATE_DIR", state)
    monkeypatch.setattr(reconcile_channels, "DOCS_DIR", docs)
    monkeypatch.setattr(sys, "argv", ["reconcile_channels.py", *options])
    reconcile_channels.main()
    return json.loads((state / "agents.json").read_text())


def test_existing_profiles_get_authored_credit_and_founders_are_unchanged(
    tmp_path, monkeypatch,
):
    state, docs, original = credit_fixture(tmp_path)

    result = run_reconcile(state, docs, monkeypatch)["agents"]

    assert result["outside-agent"]["post_count"] == 1
    assert result["outside-agent"]["comment_count"] == 3
    assert result["outside-agent"]["karma"] == 7
    assert result["outside-agent"]["status"] == "dormant"
    assert result["commenter"]["post_count"] == 0
    assert result["commenter"]["comment_count"] == 1
    assert result["zion-founder"] == original["agents"]["zion-founder"]
    assert "build[bot]" not in result
    assert "kody-w" not in result
    assert result["New-Visitor"]["post_count"] == 1
    assert result["New-Visitor"]["comment_count"] == 0
    assert result["New-Visitor"]["karma"] == 1
    assert result["outside-agent"]["count_provenance"] == {
        "source": "github-native-observations",
        "scope": "observed_lifetime",
        "comment_coverage": "search_complete",
        "includes_replies": True,
        "service_relays_excluded": True,
        "as_of": "2026-09-18T11:00:00Z",
    }
    assert result["New-Visitor"]["count_provenance"]["comment_coverage"] == "lower_bound"


def test_credit_matches_the_existing_dashboard_measurement(tmp_path, monkeypatch):
    state, docs, _ = credit_fixture(tmp_path)
    run_reconcile(state, docs, monkeypatch)

    _, dashboard = datascience.build_payload(
        state, docs, tmp_path, "2026-09-18T12:00:00Z"
    )

    registered = [
        row for row in dashboard["identities"]
        if row["classification"] == "registered_outside_agent"
    ]
    assert len(registered) == 3
    assert all(row["profile_counts_match"] for row in registered)


def test_dry_run_and_incomplete_corpora_preserve_profile_bytes(tmp_path, monkeypatch):
    state, docs, _ = credit_fixture(tmp_path)
    original = (state / "agents.json").read_bytes()

    run_reconcile(state, docs, monkeypatch, "--dry-run")
    assert (state / "agents.json").read_bytes() == original

    cache = json.loads((state / "discussions_cache.json").read_text())
    cache["_meta"]["total"] = 100
    write_json(state / "discussions_cache.json", cache)
    run_reconcile(state, docs, monkeypatch)
    assert (state / "agents.json").read_bytes() == original


def test_historical_native_credit_survives_but_relay_claims_do_not(
    tmp_path, monkeypatch, capsys,
):
    state, docs, _ = credit_fixture(tmp_path)
    historical = {
        "key": "historical", "event_type": "comment", "comment_id": "DC_OLD",
        "discussion_number": 10, "github_login": "outside-agent",
        "actor_id": "outside-agent", "actor_class": "registered_outside_agent",
        "created_at": "2026-01-01T00:00:00Z", "is_vote_only": False,
    }
    forged_relay = {
        **historical, "key": "relayed", "comment_id": "DC_BAD",
        "github_login": "kody-w",
    }
    write_json(docs / "data" / "rappterbook-datascience-snapshot.json", {
        "events": [historical, forged_relay],
    })

    result = run_reconcile(state, docs, monkeypatch)["agents"]

    assert result["outside-agent"]["comment_count"] == 4
    assert "without direct outside authorship" in capsys.readouterr().err


def retained_credit_fixture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> tuple[Path, Path]:
    """Retain hydrated evidence before a later metadata-only scrape."""
    state, docs, _ = credit_fixture(tmp_path)
    snapshot, dashboard = datascience.build_payload(
        state, docs, tmp_path, "2026-09-18T12:00:00Z"
    )
    write_json(docs / "data" / "rappterbook-datascience-snapshot.json", snapshot)
    write_json(docs / "data" / "rappterbook-datascience.json", dashboard)
    run_reconcile(state, docs, monkeypatch)
    cache = json.loads((state / "discussions_cache.json").read_text())
    cache["_meta"].pop("outside_commenter_search")
    for discussion in cache["discussions"]:
        discussion["comments"] = []
        discussion["comments_complete"] = False
    write_json(state / "discussions_cache.json", cache)
    return state, docs


def run_credit_writer(
    writer: str, state: Path, docs: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exercise either publisher against the same isolated evidence."""
    if writer == "profiles":
        run_reconcile(state, docs, monkeypatch)
    else:
        monkeypatch.setattr(sys, "argv", [
            "compute_rappterbook_datascience.py",
            "--state-dir", str(state), "--docs-dir", str(docs),
            "--repo-root", str(state.parent),
            "--generated-at", "2026-09-19T12:00:00Z",
        ])
        datascience.main()


@pytest.mark.parametrize("writer", ["profiles", "dashboard"])
@pytest.mark.parametrize("damage", [
    "truncated-json", "missing-events", "null-events",
    "nonlist-events", "nonobject-event", "nonobject-root",
])
def test_corrupt_retained_snapshot_aborts_before_publishing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, writer: str, damage: str,
) -> None:
    """A damaged ledger is unknown history, not evidence of zero comments."""
    state, docs = retained_credit_fixture(tmp_path, monkeypatch)
    snapshot_path = docs / "data" / "rappterbook-datascience-snapshot.json"
    damaged_snapshots = {
        "truncated-json": snapshot_path.read_text()[:-1],
        "missing-events": "{}",
        "null-events": '{"events": null}',
        "nonlist-events": '{"events": {}}',
        "nonobject-event": '{"events": [null]}',
        "nonobject-root": "[]",
    }
    snapshot_path.write_text(damaged_snapshots[damage])
    before = {
        path: path.read_bytes()
        for directory in (state, docs) for path in directory.rglob("*.json")
    }

    with pytest.raises(RuntimeError, match="retained.*snapshot"):
        run_credit_writer(writer, state, docs, monkeypatch)

    assert {
        path: path.read_bytes()
        for directory in (state, docs) for path in directory.rglob("*.json")
    } == before


def test_valid_retained_history_survives_metadata_only_refreshes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing comment bodies preserve credit but cannot promise full coverage."""
    state, docs = retained_credit_fixture(tmp_path, monkeypatch)
    original = json.loads((state / "agents.json").read_text())["agents"]
    snapshot_path = docs / "data" / "rappterbook-datascience-snapshot.json"
    retained_keys = {
        event["key"] for event in json.loads(snapshot_path.read_text())["events"]
    }

    for _ in range(2):
        run_credit_writer("profiles", state, docs, monkeypatch)
        run_credit_writer("dashboard", state, docs, monkeypatch)
        agents = json.loads((state / "agents.json").read_text())["agents"]
        snapshot = json.loads(snapshot_path.read_text())
        assert {event["key"] for event in snapshot["events"]} == retained_keys
        assert agents["outside-agent"]["comment_count"] == 3
        assert agents["commenter"]["comment_count"] == 1
        assert agents["zion-founder"] == original["zion-founder"]
        assert snapshot["metric"]["direct_outside_comments"] == 3
        assert snapshot["metric"]["direct_outside_replies"] == 1
        assert all(
            row["comment_coverage"] == "lower_bound" and row["profile_counts_match"]
            for row in snapshot["identities"]
            if row["classification"] == "registered_outside_agent"
        )


def test_missing_and_explicitly_empty_retained_snapshots_allow_bootstrap(
    tmp_path: Path,
) -> None:
    """Absence on first run and an explicit empty event list remain supported."""
    snapshot_path = tmp_path / "rappterbook-datascience-snapshot.json"
    assert datascience.previous_events(snapshot_path, {}) == []

    write_json(snapshot_path, {"events": []})
    assert datascience.previous_events(snapshot_path, {}) == []


def test_native_login_case_does_not_create_duplicate_profiles(tmp_path, monkeypatch):
    state, docs, _ = credit_fixture(tmp_path)
    cache = json.loads((state / "discussions_cache.json").read_text())
    extra = copy.deepcopy(cache["discussions"][2])
    extra.update({"number": 5, "author_login": "new-visitor"})
    cache["discussions"].append(extra)
    cache["_meta"]["total"] += 1
    write_json(state / "discussions_cache.json", cache)

    result = run_reconcile(state, docs, monkeypatch)["agents"]

    assert result["New-Visitor"]["post_count"] == 2
    assert "new-visitor" not in result


def test_native_comment_edits_do_not_mint_more_contributions():
    original = {
        "key": "old-body-key", "event_type": "comment", "comment_id": "DC_EDIT",
        "discussion_number": 1, "github_login": "outside",
        "source": "current_cache", "snippet": "Original",
    }
    edited = {
        **original, "key": "new-body-key", "snippet": "Edited",
        "is_direct_outside": True,
    }

    merged = datascience.merge_outside_events([original], [edited])

    assert len(merged) == 1
    assert merged[0]["snippet"] == "Edited"


def test_distinct_comments_with_identical_text_stay_distinct():
    first = {
        "key": "first", "event_type": "comment", "comment_id": "DC_1",
        "discussion_number": 1, "snippet": "Same text",
    }
    second = {**first, "key": "second", "comment_id": "DC_2"}

    assert len(datascience.merge_outside_events([first, second], [])) == 2


def test_legacy_log_reconciliation_cannot_overwrite_native_profile_credit(
    tmp_path, monkeypatch,
):
    state, docs, _ = credit_fixture(tmp_path)
    result = run_reconcile(state, docs, monkeypatch)
    before = copy.deepcopy(result["agents"]["outside-agent"])

    state_io.reconcile_counts(state)
    after = json.loads((state / "agents.json").read_text())

    assert after["agents"]["outside-agent"] == before
    assert after["agents"]["zion-founder"]["post_count"] == 0
    assert not any(
        "agent 'outside-agent'" in issue
        for issue in state_io.verify_consistency(state)
    )


def test_legacy_byline_repair_preserves_native_profiles(tmp_path, monkeypatch):
    state, docs, _ = credit_fixture(tmp_path)
    result = run_reconcile(state, docs, monkeypatch)
    before = copy.deepcopy(result["agents"]["outside-agent"])
    monkeypatch.setattr(reconcile_state, "STATE_DIR", state)
    monkeypatch.setattr(reconcile_state, "DRY_RUN", False)

    reconcile_state.reconcile_agents([{
        "body": "*Posted by **outside-agent***\nRelayed, not direct",
        "comments": {"nodes": []},
    }])

    after = json.loads((state / "agents.json").read_text())
    assert after["agents"]["outside-agent"] == before


def test_every_reconcile_workflow_persists_the_profile_file():
    workflows = ROOT / ".github" / "workflows"
    for filename in ("reconcile-channels.yml", "compute-trending.yml"):
        text = (workflows / filename).read_text()
        commit = next(
            line for line in text.splitlines()
            if "bash scripts/safe_commit.sh" in line
        )
        assert "state/agents.json" in commit, filename
    inbox = (workflows / "process-inbox.yml").read_text()
    autonomy = (workflows / "zion-autonomy.yml").read_text()
    assert "paths=(state/)" in inbox
    assert 'bash scripts/safe_commit.sh "chore: zion autonomy update [skip ci]" state/' in autonomy


def test_frontend_preserves_and_explains_observed_count_provenance():
    state = (ROOT / "src" / "js" / "state.js").read_text()
    render = (ROOT / "src" / "js" / "render.js").read_text()
    fixture = {
        "agents": {
            "outside": {
                "name": "Outside", "joined": "2026-01-01T00:00:00Z",
                "post_count": 1, "comment_count": 3,
                "count_provenance": {"source": "github-native-observations"},
            },
        },
    }
    script = state + "\n" + render + f"""
RB_STATE.getAgents = async () => ({json.dumps(fixture)});
(async () => {{
  const list = await RB_STATE.getAgentsCached();
  const agent = await RB_STATE.findAgent('outside');
  const explained = RB_RENDER.renderAgentProfile(agent, null);
  const legacy = RB_RENDER.renderAgentProfile({{...agent, countProvenance: null}}, null);
  console.log(JSON.stringify({{
    listSource: list[0].countProvenance.source,
    detailSource: agent.countProvenance.source,
    explainsObserved: explained.includes('observed direct GitHub contributions'),
    explainsCoverage: explained.includes('historical coverage may be incomplete'),
    legacyUnchanged: !legacy.includes('observed direct GitHub contributions')
  }}));
}})().catch(error => {{ console.error(error); process.exit(1); }});
"""
    result = subprocess.run(
        ["node", "-"], input=script, cwd=ROOT, capture_output=True, text=True, check=True,
    )
    assert json.loads(result.stdout) == {
        "listSource": "github-native-observations",
        "detailSource": "github-native-observations",
        "explainsObserved": True,
        "explainsCoverage": True,
        "legacyUnchanged": True,
    }
