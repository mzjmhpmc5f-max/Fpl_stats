"""FBref access via soccerdata.

FBref is a legitimate public source that supports the "Share & Export" CSV
flow in the browser. soccerdata automates the same publicly-served pages
through a real (Selenium-driven) browser rather than bypassing any
protection, and caches every page it downloads under its data directory so a
weekly run only fetches what changed.

FBref now requires a real Chrome/Chromium binary to render its player-stats
tables (plain HTTP requests are blocked), so these functions must run
somewhere a browser is actually available -- see the README for setup.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import soccerdata as sd

from .config import FBREF_LEAGUE, PLAYER_SEASON_STAT_TYPES


def flatten_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Collapse soccerdata's MultiIndex columns (e.g. ("Passing", "Cmp%"))
    into single strings ("Passing_Cmp%") so tables are plain, flat CSVs.
    """
    if isinstance(df.columns, pd.MultiIndex):
        df = df.copy()
        df.columns = [
            "_".join(
                str(level) for level in col if level and "Unnamed" not in str(level)
            ).strip("_")
            for col in df.columns
        ]
    return df


def make_reader(
    season: str,
    league: str = FBREF_LEAGUE,
    path_to_browser: str | None = None,
    headless: bool = True,
    data_dir: Path | None = None,
) -> sd.FBref:
    """Build a soccerdata FBref reader.

    `path_to_browser` should point at a Chrome/Chromium binary if it isn't
    on the default system path (e.g. a local Chromium install).
    """
    kwargs: dict = {}
    if path_to_browser:
        kwargs["path_to_browser"] = path_to_browser
    if data_dir:
        kwargs["data_dir"] = data_dir
    return sd.FBref(leagues=league, seasons=season, headless=headless, **kwargs)


def fetch_player_season_stats(
    reader: sd.FBref, stat_types: tuple[str, ...] = PLAYER_SEASON_STAT_TYPES
) -> dict[str, pd.DataFrame]:
    """Season-cumulative player tables (standard/shooting/misc/playing_time/keeper).

    These are the stat types soccerdata's FBref reader exposes at
    player-season granularity; snapshot them each week to track how season
    totals evolve.
    """
    tables = {}
    for stat_type in stat_types:
        df = reader.read_player_season_stats(stat_type=stat_type)
        tables[stat_type] = flatten_columns(df).reset_index()
    return tables


def fetch_schedule(reader: sd.FBref) -> pd.DataFrame:
    """Full season fixture list, including FBref's own "week" (gameweek) column."""
    return flatten_columns(reader.read_schedule()).reset_index()


def match_ids_for_gameweek(schedule: pd.DataFrame, gameweek: int) -> list[str]:
    """Game IDs for every match played in the given Premier League gameweek."""
    if "week" not in schedule.columns:
        raise KeyError(
            "schedule is missing a 'week' column; FBref may have changed its schema"
        )
    matches = schedule[schedule["week"].astype(str) == str(gameweek)]
    return matches["game_id"].dropna().unique().tolist()


def fetch_player_match_stats_for_gameweek(
    reader: sd.FBref, gameweek: int, stat_type: str = "summary"
) -> pd.DataFrame:
    """Per-player, per-match rows for one gameweek.

    FBref's "summary" match table combines shooting, passing and defensive
    action counts (tackles, interceptions, blocks) for each player in a
    single row, which is the finest-grained legitimately-available breakdown
    per FBref/soccerdata for a single gameweek.
    """
    schedule = fetch_schedule(reader)
    match_ids = match_ids_for_gameweek(schedule, gameweek)
    if not match_ids:
        raise ValueError(f"No matches found for gameweek {gameweek} in the schedule")
    df = reader.read_player_match_stats(stat_type=stat_type, match_id=match_ids)
    return flatten_columns(df).reset_index()
