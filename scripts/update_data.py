#!/usr/bin/env python3
"""Weekly FPL data pull. See README.md for usage.

Example:
    python scripts/update_data.py
    python scripts/update_data.py --all --sleep 0.5
    python scripts/update_data.py --player-ids 351,353,233
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fpl_pipeline.pipeline import run_update  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-dir", type=Path, default=Path("data"),
        help="Directory to write CSVs into (default: ./data)",
    )
    parser.add_argument(
        "--min-minutes", type=int, default=1,
        help="Only pull per-gameweek detail for players with at least this many minutes played this season (default: 1, i.e. skip unused players). Ignored if --player-ids or --all is set.",
    )
    parser.add_argument(
        "--player-ids", type=str, default=None,
        help="Comma-separated FPL element IDs to restrict the per-player pull to (overrides --min-minutes).",
    )
    parser.add_argument(
        "--all", action="store_true",
        help="Pull per-gameweek detail for every player, ignoring --min-minutes.",
    )
    parser.add_argument(
        "--sleep", type=float, default=0.3,
        help="Seconds to wait between per-player requests (default: 0.3).",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Fetch bootstrap-static only, print a summary, and skip writing/per-player fetches.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    player_ids = None
    if args.player_ids:
        player_ids = [int(x) for x in args.player_ids.split(",") if x.strip()]

    result = run_update(
        data_dir=args.data_dir,
        min_minutes=args.min_minutes,
        player_ids=player_ids,
        all_players=args.all,
        sleep_seconds=args.sleep,
        dry_run=args.dry_run,
    )

    print(
        f"\nDone. GW={result.gw} | teams={result.teams_written} | "
        f"static_players={result.static_players_written} | fixtures={result.fixtures_written} | "
        f"players_fetched={result.players_fetched} | gw_history_rows={result.gw_history_rows} | "
        f"season_history_rows={result.season_history_rows}"
    )
    if result.failed_player_ids:
        print(f"WARNING: {len(result.failed_player_ids)} player fetches failed: {result.failed_player_ids}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
