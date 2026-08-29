import pandas as pd
import pytest

from fpl_data.fbref_source import flatten_columns, match_ids_for_gameweek


def test_flatten_columns_joins_multiindex_levels():
    df = pd.DataFrame(
        [[1, 2]],
        columns=pd.MultiIndex.from_tuples([("Passing", "Cmp%"), ("Unnamed: 0", "Player")]),
    )

    flat = flatten_columns(df)

    assert list(flat.columns) == ["Passing_Cmp%", "Player"]


def test_flatten_columns_leaves_plain_columns_untouched():
    df = pd.DataFrame({"player": ["A"], "team": ["B"]})

    assert list(flatten_columns(df).columns) == ["player", "team"]


def test_match_ids_for_gameweek_filters_by_week():
    schedule = pd.DataFrame(
        {
            "week": ["3", "3", "4"],
            "game_id": ["m1", "m2", "m3"],
        }
    )

    assert sorted(match_ids_for_gameweek(schedule, 3)) == ["m1", "m2"]
    assert match_ids_for_gameweek(schedule, 4) == ["m3"]
    assert match_ids_for_gameweek(schedule, 99) == []


def test_match_ids_for_gameweek_requires_week_column():
    schedule = pd.DataFrame({"game_id": ["m1"]})

    with pytest.raises(KeyError):
        match_ids_for_gameweek(schedule, 3)
