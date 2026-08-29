from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from fpl_pipeline.api_client import FPLAPIError, FPLClient
from fpl_pipeline.csv_store import overwrite_csv, upsert_csv
from fpl_pipeline import transform


def current_gameweek(events: list[dict]) -> int | None:
    for e in events:
        if e.get("is_current"):
            return e["id"]
    for e in events:
        if e.get("is_next"):
            return e["id"]
    return None


def select_player_ids(elements: list[dict], min_minutes: int, all_players: bool) -> list[int]:
    if all_players:
        return [e["id"] for e in elements]
    return [e["id"] for e in elements if (e.get("minutes") or 0) >= min_minutes]


@dataclass
class UpdateResult:
    gw: int | None
    teams_written: int = 0
    static_players_written: int = 0
    fixtures_written: int = 0
    players_fetched: int = 0
    gw_history_rows: int = 0
    season_history_rows: int = 0
    failed_player_ids: list[int] = field(default_factory=list)


def run_update(
    data_dir: Path,
    min_minutes: int = 1,
    player_ids: list[int] | None = None,
    all_players: bool = False,
    sleep_seconds: float = 0.3,
    dry_run: bool = False,
    client: FPLClient | None = None,
    log=print,
) -> UpdateResult:
    client = client or FPLClient()
    fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    bootstrap = client.bootstrap_static()
    gw = current_gameweek(bootstrap["events"])
    result = UpdateResult(gw=gw)
    log(f"Fetched bootstrap-static: {len(bootstrap['elements'])} players, current gw={gw}")

    if dry_run:
        log("--dry-run: skipping writes and per-player fetches")
        return result

    teams = transform.teams_rows(bootstrap)
    result.teams_written = overwrite_csv(data_dir / "teams.csv", teams, transform.TEAMS_FIELDS)

    static_rows = transform.static_player_rows(bootstrap, fetched_at, gw)
    result.static_players_written = overwrite_csv(
        data_dir / "players_static_latest.csv", static_rows, transform.STATIC_FIELDS
    )
    if gw is not None:
        overwrite_csv(data_dir / "snapshots" / f"players_static_gw{gw}.csv", static_rows, transform.STATIC_FIELDS)

    fixtures = client.fixtures()
    result.fixtures_written = overwrite_csv(
        data_dir / "fixtures.csv", transform.fixtures_rows(fixtures, bootstrap), transform.FIXTURES_FIELDS
    )

    web_name_by_id = {e["id"]: e["web_name"] for e in bootstrap["elements"]}
    target_ids = player_ids or select_player_ids(bootstrap["elements"], min_minutes, all_players)
    log(f"Fetching element-summary for {len(target_ids)} players...")

    all_gw_rows: list[dict] = []
    all_season_rows: list[dict] = []
    for i, element_id in enumerate(target_ids, start=1):
        try:
            summary = client.element_summary(element_id)
        except FPLAPIError as exc:
            log(f"  [{i}/{len(target_ids)}] element {element_id} FAILED: {exc}")
            result.failed_player_ids.append(element_id)
            continue
        web_name = web_name_by_id.get(element_id, str(element_id))
        all_gw_rows.extend(transform.gw_history_rows(element_id, web_name, summary))
        all_season_rows.extend(transform.season_history_rows(element_id, web_name, summary))
        result.players_fetched += 1
        if sleep_seconds and i < len(target_ids):
            time.sleep(sleep_seconds)

    result.gw_history_rows = upsert_csv(
        data_dir / "players_gw_history.csv",
        all_gw_rows,
        key_fields=["element_id", "round"],
        fieldnames=transform.GW_HISTORY_FIELDS,
    )
    result.season_history_rows = upsert_csv(
        data_dir / "players_season_history.csv",
        all_season_rows,
        key_fields=["element_id", "season_name"],
        fieldnames=transform.SEASON_HISTORY_FIELDS,
    )
    return result
