import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fpl_pipeline.csv_store import read_rows
from fpl_pipeline.pipeline import current_gameweek, run_update, select_player_ids

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def load(name: str):
    return json.loads((FIXTURES_DIR / name).read_text())


class FakeClient:
    """Stands in for FPLClient, serving fixture JSON instead of hitting the network."""

    def __init__(self):
        self.bootstrap = load("bootstrap_static_sample.json")
        self.fixture_list = load("fixtures_sample.json")
        self.summaries = {
            351: load("element_summary_351_sample.json"),
            233: load("element_summary_233_sample.json"),
        }
        self.element_summary_calls = []

    def bootstrap_static(self):
        return self.bootstrap

    def fixtures(self):
        return self.fixture_list

    def element_summary(self, element_id):
        self.element_summary_calls.append(element_id)
        return self.summaries[element_id]


def test_current_gameweek_prefers_is_current():
    events = [
        {"id": 2, "is_current": False, "is_next": False},
        {"id": 3, "is_current": True, "is_next": False},
        {"id": 4, "is_current": False, "is_next": True},
    ]
    assert current_gameweek(events) == 3


def test_select_player_ids_filters_by_minutes():
    elements = [{"id": 1, "minutes": 0}, {"id": 2, "minutes": 90}]
    assert select_player_ids(elements, min_minutes=1, all_players=False) == [2]
    assert select_player_ids(elements, min_minutes=1, all_players=True) == [1, 2]


def test_run_update_writes_all_expected_csvs(tmp_path):
    client = FakeClient()
    result = run_update(data_dir=tmp_path, min_minutes=1, client=client, sleep_seconds=0, log=lambda *a: None)

    # Bench player (999, minutes=0) should be skipped by the default min_minutes filter.
    assert set(client.element_summary_calls) == {351, 233}
    assert result.gw == 3
    assert result.players_fetched == 2

    teams = read_rows(tmp_path / "teams.csv")
    assert {r["name"] for r in teams} == {"Arsenal", "Man City"}

    static = read_rows(tmp_path / "players_static_latest.csv")
    assert len(static) == 3  # includes the unplayed bench player
    haaland = next(r for r in static if r["web_name"] == "Haaland")
    assert haaland["expected_goals"] == "3.85"
    assert haaland["defensive_contribution"] == "2"

    snapshot = read_rows(tmp_path / "snapshots" / "players_static_gw3.csv")
    assert len(snapshot) == 3

    fixtures = read_rows(tmp_path / "fixtures.csv")
    assert fixtures[0]["team_h_name"] == "Man City"
    assert fixtures[0]["team_a_name"] == "Arsenal"

    gw_history = read_rows(tmp_path / "players_gw_history.csv")
    assert len(gw_history) == 3  # Haaland x2 rounds + Bruno x1 round
    haaland_r2 = next(r for r in gw_history if r["element_id"] == "351" and r["round"] == "2")
    assert haaland_r2["expected_goals"] == "1.60"
    assert haaland_r2["transfers_balance"] == "20000"

    season_history = read_rows(tmp_path / "players_season_history.csv")
    assert len(season_history) == 1
    assert season_history[0]["season_name"] == "2024/25"


def test_run_update_upserts_across_two_runs_without_duplicating(tmp_path):
    client = FakeClient()
    run_update(data_dir=tmp_path, min_minutes=1, client=client, sleep_seconds=0, log=lambda *a: None)
    # Re-run later in the week: GW1/GW2 rows should be updated in place, not duplicated,
    # and a newly-appeared GW3 row should be added alongside them.
    client.summaries[351]["history"].append(
        {
            "element": 351, "fixture": 30, "opponent_team": 1, "team_id": 11,
            "total_points": 10, "was_home": True, "kickoff_time": "2026-08-30T14:00:00Z",
            "round": 3, "minutes": 90, "starts": 1,
            "goals_scored": 1, "assists": 0, "clean_sheets": 0, "goals_conceded": 1,
            "own_goals": 0, "penalties_saved": 0, "penalties_missed": 0,
            "yellow_cards": 0, "red_cards": 0, "saves": 0, "bonus": 1, "bps": 20,
            "influence": "40.0", "creativity": "5.0", "threat": "60.0", "ict_index": "10.5",
            "value": 150, "selected": 4400000, "transfers_in": 60000, "transfers_out": 15000,
            "expected_goals": "0.90", "expected_assists": "0.02",
            "expected_goal_involvements": "0.92", "expected_goals_conceded": "1.20",
            "defensive_contribution": 0,
        }
    )
    run_update(data_dir=tmp_path, min_minutes=1, client=client, sleep_seconds=0, log=lambda *a: None)

    gw_history = read_rows(tmp_path / "players_gw_history.csv")
    haaland_rows = [r for r in gw_history if r["element_id"] == "351"]
    assert len(haaland_rows) == 3
    assert {r["round"] for r in haaland_rows} == {"1", "2", "3"}


def test_dry_run_skips_writes(tmp_path):
    client = FakeClient()
    run_update(data_dir=tmp_path, dry_run=True, client=client, log=lambda *a: None)
    assert not (tmp_path / "teams.csv").exists()
    assert client.element_summary_calls == []
