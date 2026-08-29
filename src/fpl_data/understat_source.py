"""Understat access via understatapi (a documented, public wrapper around
Understat's own JSON endpoints -- not a scrape of the rendered HTML page).
"""

from __future__ import annotations

import pandas as pd
from understatapi import UnderstatClient

from .config import UNDERSTAT_LEAGUE

NUMERIC_COLUMNS = (
    "games",
    "time",
    "goals",
    "xG",
    "assists",
    "xA",
    "shots",
    "key_passes",
    "yellow_cards",
    "red_cards",
    "npg",
    "npxG",
    "xGChain",
    "xGBuildup",
)


def fetch_league_player_season(
    season: str, league: str = UNDERSTAT_LEAGUE
) -> pd.DataFrame:
    """Season-cumulative xG/xA table for every player in the league.

    `season` is Understat's start-year format, e.g. "2025" for the 2025-26
    season.
    """
    with UnderstatClient() as client:
        data = client.league(league=league).get_player_data(season=season)
    df = pd.DataFrame(data)
    for col in NUMERIC_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df
