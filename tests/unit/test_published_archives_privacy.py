"""Guard: published league-history archives must never leak owner last names.

The archives in ``docs/data/`` are served publicly via GitHub Pages. Owner
identifiers are first-name/handle only (e.g. "Adam", "th3", "unk1"), optionally
followed by a single last initial to tell apart members who share a first name
(e.g. "Jason T"). Anything longer after a space implies a "First Last" leak.
NFL player names (full names in rosters) are public data and intentionally not
checked.
"""

import json
import re
from pathlib import Path

import pytest

DOCS_DATA = Path(__file__).resolve().parents[2] / "docs" / "data"

# a single token, optionally followed by one capital initial: "Adam", "Jason T"
_OWNER_ID = re.compile(r"\S+( [A-Z])?")


def _league_history_owners() -> set[str]:
    data = json.loads((DOCS_DATA / "league_history.json").read_text())
    owners: set[str] = set()
    for season in data.get("seasons", []):
        for team in season.get("standings", []):
            owners.add(team.get("owner"))
        for key in ("champion", "runner_up", "best_record"):
            entry = season.get(key)
            if entry:
                owners.add(entry.get("owner"))
    return {o for o in owners if o}


def _auction_owners() -> set[str]:
    data = json.loads((DOCS_DATA / "auction_prices.json").read_text())
    owners: set[str] = set()
    for season in data.get("seasons", {}).values():
        owners.update((season.get("owners") or {}).keys())
    return owners


@pytest.mark.parametrize("owner", sorted(_league_history_owners() | _auction_owners()))
def test_owner_identifier_has_no_last_name(owner: str) -> None:
    assert _OWNER_ID.fullmatch(owner), (
        f"Owner identifier {owner!r} is more than a first name and an initial — "
        f"possible last-name leak into the publicly-served docs/data archives."
    )


@pytest.mark.parametrize(
    "owner", ["Jason Smith", "Jason Sm", "Jason t", "Jason T.", " Jason", "Jason T "]
)
def test_owner_identifier_rejects_last_names(owner: str) -> None:
    assert not _OWNER_ID.fullmatch(owner)
