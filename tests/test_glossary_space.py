"""Space means one thing: a post tagged [SPACE], a live group conversation (CLAUDE.md, LORE.md).
A map place is a pin. This fails if a page calls a pin a Space again (it did until #21953)."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PIN_AS_SPACE = re.compile(r"View Space|pin[^\n]{0,40}\bspace\b|\bspace\b[^\n]{0,40}\bpin\b", re.IGNORECASE)


def test_no_page_calls_a_pin_a_space() -> None:
    hits = []
    for path in sorted((ROOT / "src" / "js").glob("*.js")):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if "whiteSpace" in line or "white-space" in line:
                continue
            if PIN_AS_SPACE.search(line):
                hits.append(f"{path.name}:{n}: {line.strip()[:120]}")
    assert not hits, "a pin is called a Space (Space means a [SPACE] post):\n" + "\n".join(hits)


def test_glossary_defines_pin_and_village() -> None:
    lore = (ROOT / "LORE.md").read_text(encoding="utf-8")
    assert "| **Pin** |" in lore and "| **Village** |" in lore
