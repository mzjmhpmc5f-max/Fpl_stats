import pandas as pd

from fpl_data.merge import attach_understat, unmatched_understat_players, upsert_history


def _fbref_gw():
    return pd.DataFrame(
        {
            "player": ["Erling Haaland", "Bruno Fernandes"],
            "team": ["Man City", "Man Utd"],
            "Performance_Sh": [5, 2],
        }
    )


def _understat_season():
    return pd.DataFrame(
        {
            "player_name": ["Erling Haaland", "Bruno Fernandes", "Some Bench Player"],
            "team_title": ["Manchester City", "Manchester United", "Fulham"],
            "xG": [8.4, 1.1, 0.2],
            "xA": [0.5, 3.2, 0.0],
        }
    )


def test_attach_understat_merges_xg_xa_onto_fbref_rows():
    merged = attach_understat(_fbref_gw(), _understat_season())

    assert list(merged["understat_xG"]) == [8.4, 1.1]
    assert list(merged["understat_xA"]) == [0.5, 3.2]
    assert (merged["match_type"] == "exact").all()


def test_unmatched_understat_players_reports_leftovers():
    unmatched = unmatched_understat_players(_fbref_gw(), _understat_season())

    assert list(unmatched["player_name"]) == ["Some Bench Player"]


def test_upsert_history_creates_and_overwrites_by_key(tmp_path):
    history_path = tmp_path / "history" / "players_history.csv"

    gw3 = pd.DataFrame({"gameweek": [3, 3], "player": ["Haaland", "Fernandes"], "team": ["Man City", "Man Utd"], "shots": [5, 2]})
    upsert_history(history_path, gw3, key_columns=["gameweek", "player", "team"])

    gw4 = pd.DataFrame({"gameweek": [4], "player": ["Haaland"], "team": ["Man City"], "shots": [7]})
    upsert_history(history_path, gw4, key_columns=["gameweek", "player", "team"])

    # Re-running gameweek 3 with corrected data should replace, not duplicate, that row.
    gw3_corrected = pd.DataFrame({"gameweek": [3], "player": ["Haaland"], "team": ["Man City"], "shots": [6]})
    result = upsert_history(history_path, gw3_corrected, key_columns=["gameweek", "player", "team"])

    haaland_rows = result[(result["player"] == "Haaland") & (result["gameweek"] == 3)]
    assert len(haaland_rows) == 1
    assert haaland_rows.iloc[0]["shots"] == 6
    # Fernandes gw3 and Haaland gw4 rows should be untouched.
    assert len(result) == 3
