import pytest
from producer.espn_producer import parse_game, parse_round, parse_standing

# -- test parse_round -----------------------------------------------------------------------------------

def make_comp(alt_note="", notes_headline=""):
    comp = {}

    if alt_note:
        comp["altGameNote"] = alt_note

    if notes_headline:
        comp["notes"] = [{"headline": notes_headline}]

    return comp

def test_parse_round_returns_none_when_no_note():
    assert parse_round({}, {}) is None

def test_parse_round_detects_final():
    comp = make_comp(alt_note="Final")
    result = parse_round({}, comp)
    assert result == "Final"

def test_parse_round_doesnt_mislabel_quarterfinal_as_final():
    comp = make_comp(alt_note="Quarterfinal")
    result = parse_round({}, comp)
    assert result != "Final"

def test_parse_round_doesnt_mislabel_semifinal_as_final():
    comp = make_comp(alt_note="Semifinal")
    result = parse_round({}, comp)
    assert result != "Final"

def test_parse_round_falls_back_to_notes_headline():
    comp = make_comp(notes_headline="Round of 16")
    result = parse_round({}, comp)
    assert result is not None

# -- test parse_game -----------------------------------------------------------------------------------

def make_competitor(home_away, team_id, name, abbr, score="2"):
    return {
        "homeAway": home_away,
        "score": score,
        "team": {
            "id": team_id,
            "displayName": name,
            "abbreviation": abbr,
            "logos": [{"href": f"https://example.com/{abbr}.png"}],
        },
    }

def make_game(details=None, status_name="STATUS_IN_PROGRESS", period=1, clock="45:00"):
    return {
        "id": "game-001",
        "date": "2024-11-30T20:00Z",
        "competitions": [{
            "competitors": [
                make_competitor("home", "h1", "Arsenal", "ARS", 2),
                make_competitor("away",  "a1", "Chelsea", "CHE", 1)
            ],
            "status": {
                "type": {"name": status_name, "detail": ""},
                "period": period,
                "displayClock": clock,
            },
            "details": details or [],
        }],
    }

def test_parse_game_basic_fields():
    result = parse_game(make_game(), "eng.1")
    assert result["game_id"] == "game-001"
    assert result["home_team"] == "ARS"
    assert result["away_team"] == "CHE"
    assert result["home_score"] == 2
    assert result["away_score"] == 1
    assert result["league"] == "eng.1"

def test_parse_game_returns_none_on_malformed_input():
    assert parse_game({}, "eng.1") is None

def test_parse_game_filters_out_shootout_goals():
    shootout_detail = {
        "scoringPlay": True,
        "shootout": True,
        "clock": {"value": 7500, "displayValue": "90:00"},
        "type": {"text": "Goal"},
        "team": {"id": "h1"},
        "athletesInvolved": [{"id": "p1", "fullName": "Player One"}],
        "ownGoal": False,
        "penaltyKick": False,
    }
    result = parse_game(make_game(details=[shootout_detail], status_name="STATUS_FINAL_PEN"), "eng.1")
    assert result["goals"] == []

def test_parse_game_filters_goals_above_7200s_in_shootout():
    late_detail = {
        "scoringPlay": True,
        "shootout": False,
        "clock": {"value": 7300, "displayValue": "121:40"},
        "type": {"text": "Goal"},
        "team": {"id": "h1"},
        "athletesInvolved": [{"id": "p1", "fullName": "Player One"}],
        "ownGoal": False,
        "penaltyKick": False,
    }
    result = parse_game(make_game(details=[late_detail], status_name="STATUS_FINAL_PEN"), "eng.1")
    assert result["goals"] == []

def test_parse_game_includes_valid_goals():
    goal_detail = {
        "scoringPlay": True,
        "shootout": False,
        "clock": {"value": 2700, "displayValue": "45:00"},
        "type": {"text": "Goal"},
        "team": {"id": "h1"},
        "athletesInvolved": [{"id": "p1", "fullName": "Player One"}],
        "ownGoal": False,
        "penaltyKick": False,
    }
    result = parse_game(make_game(details=[goal_detail]), "eng.1")
    assert len(result["goals"]) == 1
    assert result["goals"][0]["player_name"] == "Player One"
    assert result['goals'][0]['own_goal'] is False

def test_parse_game_handles_missing_score_gracefully():
    game = make_game()
    game["competitions"][0]["competitors"][0]["score"] = None
    result = parse_game(game, "eng.1")
    assert result["home_score"] == 0

# -- test parse_standing -----------------------------------------------------------------------------------

def make_standing_entry(wins=10, draws=5, losses=3, points=35):
    return {
        "team": {
            "id": "t1",
            "displayName": "Arsenal",
            "logos": [{"href": "https://example.com/ars.png"}], 
        },
        "stats": [
            {"name": "wins", "value": wins},
            {"name": "ties", "value": draws},
            {"name": "losses", "value": losses},
            {"name": "points", "value": points},
            {"name": "pointsFor", "value": 30},
            {"name": "pointsAgainst", "value": 15},
            {"name": "pointDifferential", "value": 15},
            {"name": "gamesPlayed", "value": 18},
            {"name": "rank", "value": 1},
            {"name": "deductions", "value": 0},
        ],
        "note": {"description": "UEFA Champions League Qualification", "color": "0070c0"},
    }

def test_parse_standing_basic_fields():
    result = parse_standing(make_standing_entry(), "eng.1")
    assert result["note"] == "UEFA Champions League Qualification"
    assert result["wins"] == 10
    assert result["team_id"] == "t1"
    assert result["draws"] == 5
    assert result["points"] == 35

def test_parse_standing_handles_none_on_malformed_input():
    assert parse_standing({}, "eng.1") is None

def test_parse_standing_handles_missing_logo():
    entry = make_standing_entry()
    entry["team"]["logos"] = []
    result = parse_standing(entry, "eng.1")
    assert result["logo_url"] is None

def test_parse_standing_handles_missing_note():
    entry = make_standing_entry()
    entry["note"] = {}
    result = parse_standing(entry, "eng.1")
    assert result["note"] is None
    assert result["note_color"] is None
