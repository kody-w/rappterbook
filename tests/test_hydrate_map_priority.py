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
