"""Combine one gameweek's FBref match stats with the current Understat
season snapshot, and maintain a compounding local history file.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .name_matching import load_aliases, match_players


def attach_understat(
    fbref_gw: pd.DataFrame,
    understat_season: pd.DataFrame,
    aliases_path: Path | None = None,
    fbref_name_col: str = "player",
    fbref_team_col: str = "team",
    understat_name_col: str = "player_name",
    understat_team_col: str = "team_title",
) -> pd.DataFrame:
    """Left-join Understat's season-to-date xG/xA columns onto each FBref
    gameweek row, matched by player name (see name_matching.match_players).
    """
    aliases = load_aliases(aliases_path)
    matches = match_players(
        left=fbref_gw,
        right=understat_season,
        left_name_col=fbref_name_col,
        right_name_col=understat_name_col,
        left_team_col=fbref_team_col,
        right_team_col=understat_team_col,
        aliases=aliases,
    )

    understat_indexed = understat_season.reset_index(drop=True)
    matched = matches[matches["left_index"].notna()].copy()
    matched["left_index"] = matched["left_index"].astype(int)

    understat_cols = [c for c in understat_indexed.columns if c not in (fbref_name_col,)]
    lookup = understat_indexed.loc[matched["right_index"], understat_cols].reset_index(
        drop=True
    )
    lookup = lookup.add_prefix("understat_")
    lookup.index = matched["left_index"].values
    lookup["match_type"] = matched["match_type"].values
    lookup["match_score"] = matched["score"].values

    fbref_gw = fbref_gw.reset_index(drop=True)
    merged = fbref_gw.join(lookup, how="left")
    return merged


def unmatched_understat_players(
    fbref_gw: pd.DataFrame,
    understat_season: pd.DataFrame,
    aliases_path: Path | None = None,
    fbref_name_col: str = "player",
    fbref_team_col: str = "team",
    understat_name_col: str = "player_name",
    understat_team_col: str = "team_title",
) -> pd.DataFrame:
    """Understat players this gameweek's data couldn't confidently link to an
    FBref row -- review these and add entries to config/name_aliases.json.
    """
    aliases = load_aliases(aliases_path)
    matches = match_players(
        left=fbref_gw,
        right=understat_season,
        left_name_col=fbref_name_col,
        right_name_col=understat_name_col,
        left_team_col=fbref_team_col,
        right_team_col=understat_team_col,
        aliases=aliases,
    )
    unmatched_idx = matches[matches["left_index"].isna()]["right_index"]
    return understat_season.reset_index(drop=True).loc[unmatched_idx]


def upsert_history(history_path: Path, new_rows: pd.DataFrame, key_columns: list[str]) -> pd.DataFrame:
    """Append `new_rows` to the history CSV at `history_path`, replacing any
    existing rows with the same key (so re-running a gameweek overwrites that
    gameweek's rows instead of duplicating them). Returns the full history.
    """
    history_path = Path(history_path)
    if history_path.exists():
        existing = pd.read_csv(history_path)
        key = existing[key_columns].astype(str).agg("|".join, axis=1)
        new_key = new_rows[key_columns].astype(str).agg("|".join, axis=1)
        existing = existing[~key.isin(set(new_key))]
        combined = pd.concat([existing, new_rows], ignore_index=True)
    else:
        combined = new_rows.copy()

    history_path.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(history_path, index=False)
    return combined
