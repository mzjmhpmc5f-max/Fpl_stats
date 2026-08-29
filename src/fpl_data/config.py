"""Season/league defaults and shared paths for the FPL data pipeline."""

from __future__ import annotations

from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
ALIASES_PATH = REPO_ROOT / "config" / "name_aliases.json"

FBREF_LEAGUE = "ENG-Premier League"
UNDERSTAT_LEAGUE = "EPL"

PLAYER_SEASON_STAT_TYPES = ("standard", "shooting", "misc", "playing_time", "keeper")


def current_fbref_season(today: date | None = None) -> str:
    """Return the FBref-style season code (e.g. "2526") for a Premier League
    season, assuming the season starts in August and ends the following May.
    """
    today = today or date.today()
    start_year = today.year if today.month >= 7 else today.year - 1
    return f"{start_year % 100:02d}{(start_year + 1) % 100:02d}"


def current_understat_season(today: date | None = None) -> str:
    """Return the Understat-style season code (e.g. "2025" for the 2025-26
    season), assuming the season starts in August.
    """
    today = today or date.today()
    start_year = today.year if today.month >= 7 else today.year - 1
    return str(start_year)
