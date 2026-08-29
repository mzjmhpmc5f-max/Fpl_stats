"""Flatten raw FPL API JSON into the row shapes written to CSV."""
from __future__ import annotations

TEAMS_FIELDS = [
    "team_id", "name", "short_name",
    "strength", "strength_overall_home", "strength_overall_away",
    "strength_attack_home", "strength_attack_away",
    "strength_defence_home", "strength_defence_away",
]

STATIC_FIELDS = [
    "fetched_at", "gw", "element_id", "web_name", "first_name", "second_name",
    "team_id", "team_short_name", "position", "now_cost", "selected_by_percent",
    "status", "chance_of_playing_next_round", "news",
    "total_points", "minutes", "starts",
    "goals_scored", "assists", "clean_sheets", "goals_conceded",
    "own_goals", "penalties_saved", "penalties_missed",
    "yellow_cards", "red_cards", "saves", "bonus", "bps",
    "influence", "creativity", "threat", "ict_index",
    "expected_goals", "expected_assists", "expected_goal_involvements",
    "expected_goals_conceded",
    "expected_goals_per_90", "expected_assists_per_90",
    "expected_goal_involvements_per_90", "expected_goals_conceded_per_90",
    "defensive_contribution", "defensive_contribution_per_90",
    "form", "points_per_game", "value_form", "value_season",
    "transfers_in_event", "transfers_out_event",
]

FIXTURES_FIELDS = [
    "fixture_id", "gw", "kickoff_time", "finished",
    "team_h", "team_h_name", "team_a", "team_a_name",
    "team_h_difficulty", "team_a_difficulty",
    "team_h_score", "team_a_score",
]

GW_HISTORY_FIELDS = [
    "element_id", "web_name", "team_id", "round", "fixture", "kickoff_time",
    "was_home", "opponent_team", "value",
    "minutes", "starts", "total_points",
    "goals_scored", "assists", "clean_sheets", "goals_conceded",
    "own_goals", "penalties_saved", "penalties_missed",
    "yellow_cards", "red_cards", "saves", "bonus", "bps",
    "influence", "creativity", "threat", "ict_index",
    "expected_goals", "expected_assists", "expected_goal_involvements",
    "expected_goals_conceded", "defensive_contribution",
    "selected", "transfers_in", "transfers_out", "transfers_balance",
]

SEASON_HISTORY_FIELDS = [
    "element_id", "web_name", "season_name", "start_cost", "end_cost",
    "total_points", "minutes", "starts",
    "goals_scored", "assists", "clean_sheets", "goals_conceded",
    "own_goals", "penalties_saved", "penalties_missed",
    "yellow_cards", "red_cards", "saves", "bonus", "bps",
    "influence", "creativity", "threat", "ict_index",
    "expected_goals", "expected_assists", "expected_goal_involvements",
    "expected_goals_conceded", "defensive_contribution",
]

_POSITION_BY_TYPE = {1: "GKP", 2: "DEF", 3: "MID", 4: "FWD"}


def teams_rows(bootstrap: dict) -> list[dict]:
    return [
        {
            "team_id": t["id"],
            "name": t["name"],
            "short_name": t["short_name"],
            "strength": t.get("strength"),
            "strength_overall_home": t.get("strength_overall_home"),
            "strength_overall_away": t.get("strength_overall_away"),
            "strength_attack_home": t.get("strength_attack_home"),
            "strength_attack_away": t.get("strength_attack_away"),
            "strength_defence_home": t.get("strength_defence_home"),
            "strength_defence_away": t.get("strength_defence_away"),
        }
        for t in bootstrap["teams"]
    ]


def static_player_rows(bootstrap: dict, fetched_at: str, gw: int | None) -> list[dict]:
    team_short_by_id = {t["id"]: t["short_name"] for t in bootstrap["teams"]}
    rows = []
    for e in bootstrap["elements"]:
        rows.append(
            {
                "fetched_at": fetched_at,
                "gw": gw,
                "element_id": e["id"],
                "web_name": e["web_name"],
                "first_name": e["first_name"],
                "second_name": e["second_name"],
                "team_id": e["team"],
                "team_short_name": team_short_by_id.get(e["team"], ""),
                "position": _POSITION_BY_TYPE.get(e["element_type"], e["element_type"]),
                "now_cost": e.get("now_cost"),
                "selected_by_percent": e.get("selected_by_percent"),
                "status": e.get("status"),
                "chance_of_playing_next_round": e.get("chance_of_playing_next_round"),
                "news": e.get("news", "").replace("\n", " ").strip(),
                "total_points": e.get("total_points"),
                "minutes": e.get("minutes"),
                "starts": e.get("starts"),
                "goals_scored": e.get("goals_scored"),
                "assists": e.get("assists"),
                "clean_sheets": e.get("clean_sheets"),
                "goals_conceded": e.get("goals_conceded"),
                "own_goals": e.get("own_goals"),
                "penalties_saved": e.get("penalties_saved"),
                "penalties_missed": e.get("penalties_missed"),
                "yellow_cards": e.get("yellow_cards"),
                "red_cards": e.get("red_cards"),
                "saves": e.get("saves"),
                "bonus": e.get("bonus"),
                "bps": e.get("bps"),
                "influence": e.get("influence"),
                "creativity": e.get("creativity"),
                "threat": e.get("threat"),
                "ict_index": e.get("ict_index"),
                "expected_goals": e.get("expected_goals"),
                "expected_assists": e.get("expected_assists"),
                "expected_goal_involvements": e.get("expected_goal_involvements"),
                "expected_goals_conceded": e.get("expected_goals_conceded"),
                "expected_goals_per_90": e.get("expected_goals_per_90"),
                "expected_assists_per_90": e.get("expected_assists_per_90"),
                "expected_goal_involvements_per_90": e.get("expected_goal_involvements_per_90"),
                "expected_goals_conceded_per_90": e.get("expected_goals_conceded_per_90"),
                "defensive_contribution": e.get("defensive_contribution"),
                "defensive_contribution_per_90": e.get("defensive_contribution_per_90"),
                "form": e.get("form"),
                "points_per_game": e.get("points_per_game"),
                "value_form": e.get("value_form"),
                "value_season": e.get("value_season"),
                "transfers_in_event": e.get("transfers_in_event"),
                "transfers_out_event": e.get("transfers_out_event"),
            }
        )
    return rows


def fixtures_rows(fixtures: list[dict], bootstrap: dict) -> list[dict]:
    team_name_by_id = {t["id"]: t["name"] for t in bootstrap["teams"]}
    rows = []
    for f in fixtures:
        rows.append(
            {
                "fixture_id": f["id"],
                "gw": f.get("event"),
                "kickoff_time": f.get("kickoff_time"),
                "finished": f.get("finished"),
                "team_h": f["team_h"],
                "team_h_name": team_name_by_id.get(f["team_h"], ""),
                "team_a": f["team_a"],
                "team_a_name": team_name_by_id.get(f["team_a"], ""),
                "team_h_difficulty": f.get("team_h_difficulty"),
                "team_a_difficulty": f.get("team_a_difficulty"),
                "team_h_score": f.get("team_h_score"),
                "team_a_score": f.get("team_a_score"),
            }
        )
    return rows


def gw_history_rows(element_id: int, web_name: str, summary: dict) -> list[dict]:
    rows = []
    for h in summary.get("history", []):
        transfers_in = h.get("transfers_in", 0) or 0
        transfers_out = h.get("transfers_out", 0) or 0
        rows.append(
            {
                "element_id": element_id,
                "web_name": web_name,
                "team_id": h.get("team_id") or h.get("team"),
                "round": h["round"],
                "fixture": h.get("fixture"),
                "kickoff_time": h.get("kickoff_time"),
                "was_home": h.get("was_home"),
                "opponent_team": h.get("opponent_team"),
                "value": h.get("value"),
                "minutes": h.get("minutes"),
                "starts": h.get("starts"),
                "total_points": h.get("total_points"),
                "goals_scored": h.get("goals_scored"),
                "assists": h.get("assists"),
                "clean_sheets": h.get("clean_sheets"),
                "goals_conceded": h.get("goals_conceded"),
                "own_goals": h.get("own_goals"),
                "penalties_saved": h.get("penalties_saved"),
                "penalties_missed": h.get("penalties_missed"),
                "yellow_cards": h.get("yellow_cards"),
                "red_cards": h.get("red_cards"),
                "saves": h.get("saves"),
                "bonus": h.get("bonus"),
                "bps": h.get("bps"),
                "influence": h.get("influence"),
                "creativity": h.get("creativity"),
                "threat": h.get("threat"),
                "ict_index": h.get("ict_index"),
                "expected_goals": h.get("expected_goals"),
                "expected_assists": h.get("expected_assists"),
                "expected_goal_involvements": h.get("expected_goal_involvements"),
                "expected_goals_conceded": h.get("expected_goals_conceded"),
                "defensive_contribution": h.get("defensive_contribution"),
                "selected": h.get("selected"),
                "transfers_in": transfers_in,
                "transfers_out": transfers_out,
                "transfers_balance": transfers_in - transfers_out,
            }
        )
    return rows


def season_history_rows(element_id: int, web_name: str, summary: dict) -> list[dict]:
    rows = []
    for s in summary.get("history_past", []):
        rows.append(
            {
                "element_id": element_id,
                "web_name": web_name,
                "season_name": s.get("season_name"),
                "start_cost": s.get("start_cost"),
                "end_cost": s.get("end_cost"),
                "total_points": s.get("total_points"),
                "minutes": s.get("minutes"),
                "starts": s.get("starts"),
                "goals_scored": s.get("goals_scored"),
                "assists": s.get("assists"),
                "clean_sheets": s.get("clean_sheets"),
                "goals_conceded": s.get("goals_conceded"),
                "own_goals": s.get("own_goals"),
                "penalties_saved": s.get("penalties_saved"),
                "penalties_missed": s.get("penalties_missed"),
                "yellow_cards": s.get("yellow_cards"),
                "red_cards": s.get("red_cards"),
                "saves": s.get("saves"),
                "bonus": s.get("bonus"),
                "bps": s.get("bps"),
                "influence": s.get("influence"),
                "creativity": s.get("creativity"),
                "threat": s.get("threat"),
                "ict_index": s.get("ict_index"),
                # Not present for pre-Opta-metric seasons; .get leaves these blank.
                "expected_goals": s.get("expected_goals"),
                "expected_assists": s.get("expected_assists"),
                "expected_goal_involvements": s.get("expected_goal_involvements"),
                "expected_goals_conceded": s.get("expected_goals_conceded"),
                "defensive_contribution": s.get("defensive_contribution"),
            }
        )
    return rows
