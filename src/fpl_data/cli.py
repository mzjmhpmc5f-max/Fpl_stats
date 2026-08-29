"""Weekly update entrypoint.

    python -m fpl_data.cli --gameweek 4

Fetches this gameweek's FBref match stats (shooting/passing/defensive
actions per player per match) and the current Understat season snapshot
(xG/xA), merges them, and writes:

    data/gw04/fbref_player_match_summary.csv
    data/gw04/fbref_season_<stat_type>.csv   (one per season stat type)
    data/gw04/understat_season_snapshot.csv
    data/gw04/players_combined.csv
    data/history/players_history.csv         (accumulated across gameweeks)

Requires a real Chrome/Chromium browser available to Selenium for the FBref
calls, and unrestricted network access to fbref.com and understat.com --
see README.md for setup and known limitations of restricted/sandboxed
environments.
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from . import fbref_source, understat_source
from .config import (
    ALIASES_PATH,
    DATA_DIR,
    PLAYER_SEASON_STAT_TYPES,
    current_fbref_season,
    current_understat_season,
)
from .merge import attach_understat, unmatched_understat_players, upsert_history

logger = logging.getLogger(__name__)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Weekly FPL stats pipeline")
    parser.add_argument("--gameweek", type=int, required=True)
    parser.add_argument("--fbref-season", default=current_fbref_season())
    parser.add_argument("--understat-season", default=current_understat_season())
    parser.add_argument("--path-to-browser", default=None)
    parser.add_argument("--no-headless", action="store_true")
    parser.add_argument("--out-dir", default=str(DATA_DIR))
    parser.add_argument("--skip-understat", action="store_true")
    parser.add_argument("--skip-season-tables", action="store_true")
    return parser.parse_args(argv)


def run(args: argparse.Namespace) -> None:
    out_dir = Path(args.out_dir)
    gw_dir = out_dir / f"gw{args.gameweek:02d}"
    gw_dir.mkdir(parents=True, exist_ok=True)

    reader = fbref_source.make_reader(
        season=args.fbref_season,
        path_to_browser=args.path_to_browser,
        headless=not args.no_headless,
    )

    logger.info("Fetching FBref player match stats for gameweek %s", args.gameweek)
    fbref_gw = fbref_source.fetch_player_match_stats_for_gameweek(reader, args.gameweek)
    fbref_gw.to_csv(gw_dir / "fbref_player_match_summary.csv", index=False)

    if not args.skip_season_tables:
        logger.info("Fetching FBref season-to-date player tables")
        season_tables = fbref_source.fetch_player_season_stats(
            reader, PLAYER_SEASON_STAT_TYPES
        )
        for stat_type, df in season_tables.items():
            df.to_csv(gw_dir / f"fbref_season_{stat_type}.csv", index=False)

    combined = fbref_gw
    if not args.skip_understat:
        logger.info("Fetching Understat season snapshot")
        understat_season = understat_source.fetch_league_player_season(
            args.understat_season
        )
        understat_season.to_csv(gw_dir / "understat_season_snapshot.csv", index=False)

        combined = attach_understat(fbref_gw, understat_season, aliases_path=ALIASES_PATH)

        unmatched = unmatched_understat_players(
            fbref_gw, understat_season, aliases_path=ALIASES_PATH
        )
        if len(unmatched):
            logger.warning(
                "%d Understat players could not be matched to an FBref row this "
                "gameweek; see %s. Add confident overrides to %s.",
                len(unmatched),
                gw_dir / "unmatched_understat_players.csv",
                ALIASES_PATH,
            )
            unmatched.to_csv(gw_dir / "unmatched_understat_players.csv", index=False)

    combined = combined.assign(gameweek=args.gameweek)
    combined.to_csv(gw_dir / "players_combined.csv", index=False)

    history_path = out_dir / "history" / "players_history.csv"
    upsert_history(history_path, combined, key_columns=["gameweek", "player", "team"])
    logger.info("Updated history file at %s", history_path)


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = parse_args(argv)
    run(args)


if __name__ == "__main__":
    main()
