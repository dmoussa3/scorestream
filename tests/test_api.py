import pytest
from unittest.mock import MagicMock, patch
from starlette.testclient import TestClient
from api.main import app

# ── Helper ─────────────────────────────────────────────────────────────────────
def make_mock_cursor(rows, columns):
    cursor = MagicMock()
    cursor.fetchall.return_value = rows
    cursor.description = [(col, ) for col in columns]
    return cursor

def make_mock_conn(cursor):
    conn = MagicMock()
    conn.cursor.return_value = cursor
    return conn

@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c

# ── /analytics/top-scorers ─────────────────────────────────────────────────────
@patch("api.routers.analytics.get_snowflake_connection")
def test_top_scorers_returns_results(mock_conn, client):
    cursor = make_mock_cursor(
        rows=[("Lionel Messi", "Inter Miami CF", "mls", 15, 8, 2)],
        columns=["player_name", "team_name", "league", "goals", "assists", "penalties"]
    )
    mock_conn.return_value = make_mock_conn(cursor)

    response = client.get("/analytics/top-scorers")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["player_name"] == "Lionel Messi"
    assert data[0]["goals"] == 15

@patch("api.routers.analytics.get_snowflake_connection")
def test_top_scorers_filters_by_league(mock_conn, client):
    cursor = make_mock_cursor(
        rows=[("Erling Haaland", "Manchester City", "epl", 22, 5, 4)],
        columns=["player_name", "team_name", "league", "goals", "assists", "penalties"]
    )
    mock_conn.return_value = make_mock_conn(cursor)

    response = client.get("/analytics/top-scorers?league=epl")
    assert response.status_code == 200
    call_args = cursor.execute.call_args
    assert "epl" in call_args[0][1]

@patch("api.routers.analytics.get_snowflake_connection")
def test_top_scorers_returns_empty_list(mock_conn, client):
    cursor = make_mock_cursor(rows=[], columns=["player_name", "team_name", "league", "goals", "assists", "penalties"])
    mock_conn.return_value = make_mock_conn(cursor)

    response = client.get("/analytics/top-scorers")
    assert response.status_code == 200
    assert response.json() == []

@patch("api.routers.analytics.get_snowflake_connection")
def test_top_scorers_500_on_exception(mock_conn, client):
    mock_conn.side_effect = Exception("Snowflake unavailable")

    response = client.get("/analytics/top-scorers")
    assert response.status_code == 500

def test_top_scorers_rejects_invalid_limit(client):
    response = client.get("/analytics/top-scorers?limit=0")
    assert response.status_code == 422

# ── /analytics/league-summary ──────────────────────────────────────────────────
@patch("api.routers.analytics.get_snowflake_connection")
def test_league_summary_returns_results(mock_conn, client):
    cursor = make_mock_cursor(
        rows=[("mls", 300, 850, 2.83, 140, 100, 60, "Messi")],
        columns=["league", "matches_played", "total_goals", "avg_goals_per_game", "home_wins", "away_wins", "draws", "top_scorer"]
    )
    mock_conn.return_value = make_mock_conn(cursor)

    response = client.get("/analytics/league-summary")
    assert response.status_code == 200
    data = response.json()
    assert data[0]["league"] == "mls"
    assert data[0]["total_goals"] == 850

@patch("api.routers.analytics.get_snowflake_connection")
def test_league_summary_500_on_exception(mock_conn, client):
    mock_conn.side_effect = Exception("connection error")
    response = client.get("/analytics/league-summary")
    assert response.status_code == 500

# ── /analytics/team/{team_id}/form ────────────────────────────────────────────
@patch("api.routers.analytics.get_snowflake_connection")
def test_team_form_returns_results(mock_conn, client):
    cursor = make_mock_cursor(
        rows=[("g1", "mls", "Inter Miami CF", "LA Galaxy", 3, 1, "Inter Miami CF", "WIN", "2024-10-01", 1)],
        columns=["game_id", "league", "home_team_name", "away_team_name", "home_score", "away_score", "result", "result_type", "match_date", "match_day"]
    )
    mock_conn.return_value = make_mock_conn(cursor)

    response = client.get("/analytics/team/t123/form")
    assert response.status_code == 200
    data = response.json()
    assert data[0]["result_type"] == "WIN"

@patch("api.routers.analytics.get_snowflake_connection")
def test_team_form_passes_team_id(mock_conn, client):
    cursor = make_mock_cursor(rows=[], columns=["game_id", "league", "home_team_name", "away_team_name", "home_score", "away_score", "result", "result_type", "match_date", "match_day"])
    mock_conn.return_value = make_mock_conn(cursor)

    client.get("/analytics/team/abc123/form")
    call_args = cursor.execute.call_args
    assert "abc123" in call_args[0][1]

@patch("api.routers.analytics.get_snowflake_connection")
def test_team_form_500_on_exception(mock_conn, client):
    mock_conn.side_effect = Exception("timeout")
    response = client.get("/analytics/team/t1/form")
    assert response.status_code == 500

# ── /analytics/goals/breakdown ────────────────────────────────────────────────
@patch("api.routers.analytics.get_snowflake_connection")
def test_goals_breakdown_returns_results(mock_conn, client):
    cursor = make_mock_cursor(
        rows=[("Open Play", 45, 75.0), ("Penalty", 10, 16.7), ("Own Goal", 5, 8.3)],
        columns=["goal_category", "total", "pct"]
    )
    mock_conn.return_value = make_mock_conn(cursor)

    response = client.get("/analytics/goals/breakdown")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3
    assert data[0]["goal_category"] == "Open Play"

@patch("api.routers.analytics.get_snowflake_connection")
def test_goals_breakdown_filters_by_league(mock_conn, client):
    cursor = make_mock_cursor(
        rows=[("Open Play", 20, 80.0)],
        columns=["goal_category", "total", "pct"]
    )
    mock_conn.return_value = make_mock_conn(cursor)

    response = client.get("/analytics/goals/breakdown?league=epl")
    assert response.status_code == 200
    call_args = cursor.execute.call_args
    assert "epl" in call_args[0][1]

@patch("api.routers.analytics.get_snowflake_connection")
def test_goals_breakdown_500_on_exception(mock_conn, client):
    mock_conn.side_effect = Exception("Snowflake down")
    response = client.get("/analytics/goals/breakdown")
    assert response.status_code == 500