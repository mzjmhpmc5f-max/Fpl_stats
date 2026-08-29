import json

import pandas as pd
import pytest

from fpl_data.name_matching import load_aliases, match_players, normalize_name


def test_normalize_name_strips_accents_and_punctuation():
    assert normalize_name("Martin Ødegaard") == "martin odegaard"
    assert normalize_name("Bruno G. Fernandes") == "bruno g fernandes"
    assert normalize_name(None) == ""


def test_match_players_exact_match():
    left = pd.DataFrame({"player": ["Erling Haaland", "Bruno Fernandes"], "team": ["Man City", "Man Utd"]})
    right = pd.DataFrame({"player_name": ["Erling Haaland"], "team_title": ["Manchester City"]})

    matches = match_players(
        left, right, "player", "player_name", "team", "team_title"
    )

    assert len(matches) == 1
    assert matches.iloc[0]["match_type"] == "exact"
    assert matches.iloc[0]["left_index"] == 0
    assert matches.iloc[0]["score"] == 1.0


def test_match_players_fuzzy_fallback():
    left = pd.DataFrame({"player": ["Joao Pedro"], "team": ["Chelsea"]})
    right = pd.DataFrame({"player_name": ["João Pedro Junqueira de Jesus"], "team_title": ["Chelsea"]})

    matches = match_players(left, right, "player", "player_name", "team", "team_title", threshold=0.4)

    assert matches.iloc[0]["match_type"] == "fuzzy"
    assert matches.iloc[0]["left_index"] == 0


def test_match_players_leaves_low_confidence_unmatched():
    left = pd.DataFrame({"player": ["Someone Completely Different"], "team": ["Team A"]})
    right = pd.DataFrame({"player_name": ["Totally Unrelated Name"], "team_title": ["Team B"]})

    matches = match_players(left, right, "player", "player_name", "team", "team_title")

    assert matches.iloc[0]["match_type"] == "unmatched"
    assert pd.isna(matches.iloc[0]["left_index"])


def test_match_players_uses_alias_override():
    left = pd.DataFrame({"player": ["Gabriel dos Santos Magalhães"], "team": ["Arsenal"]})
    right = pd.DataFrame({"player_name": ["Gabriel Magalhaes"], "team_title": ["Arsenal"]})

    aliases = {normalize_name("Gabriel Magalhaes"): normalize_name("Gabriel dos Santos Magalhães")}
    matches = match_players(
        left, right, "player", "player_name", "team", "team_title", aliases=aliases
    )

    assert matches.iloc[0]["match_type"] == "alias"
    assert matches.iloc[0]["left_index"] == 0


def test_load_aliases_normalizes_keys_and_values(tmp_path):
    path = tmp_path / "aliases.json"
    path.write_text(json.dumps({"Gabriel Magalhaes": "Gabriel dos Santos Magalhães"}))

    aliases = load_aliases(path)

    assert aliases == {"gabriel magalhaes": "gabriel dos santos magalhaes"}


def test_load_aliases_missing_file_returns_empty(tmp_path):
    assert load_aliases(tmp_path / "does_not_exist.json") == {}
