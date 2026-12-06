"""Map threads are hydrated even when they fall outside the 250-recent window (2026-12-06)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import hydrate_public_comments as h  # noqa: E402


def test_map_priority_numbers_collects_pins_geo_and_villages(tmp_path: Path) -> None:
    (tmp_path / "cache_shards").mkdir()
    (tmp_path / "poke_pins.json").write_text(json.dumps({"pins": [{"discussion_number": 4916}, {"discussion_number": None}]}))
    (tmp_path / "cache_shards" / "geo_index.json").write_text(json.dumps([{"number": 2031}, {"number": 4916}]))
    (tmp_path / "village_threads.json").write_text(json.dumps({"threads": {"earth-cern-001": 21879}}))
    assert h.map_priority_numbers(tmp_path) == [4916, 2031, 21879]


def test_map_priority_numbers_tolerates_missing_files(tmp_path: Path) -> None:
    assert h.map_priority_numbers(tmp_path) == []


def test_backfill_numbers_takes_oldest_unhydrated_only() -> None:
    rows = [
        {"number": 30, "comment_count": 2},
        {"number": 10, "comment_count": 0},
        {"number": 20, "comment_count": 5, "comments_complete": True},
        {"number": 5, "comment_count": 1},
        {"number": 40, "comment_count": 3, "comments_complete": False},
        {"number": 3, "comment_count": 4, "comments_complete": False, "comments_hydrated_at": "2026-12-01T00:00:00Z"},
    ]
    assert h.backfill_numbers(rows, 2) == [5, 30]
    assert h.backfill_numbers(rows, 0) == []
