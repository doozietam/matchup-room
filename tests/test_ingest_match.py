from contextlib import closing
import json
import sqlite3

import pytest

from src.ingest_match import ingest_match


@pytest.fixture
def match():
    # A made-up example: one wide, then a four sharing the same ball label.
    common = {
        "actual_delivery": "0.1",
        "batter": "Batter",
        "non_striker": "Partner",
        "bowler": "Bowler",
    }
    return {
        "info": {
            "event": {"name": "Indian Premier League"},
            "season": "2024",
            "dates": ["2024-03-22"],
            "teams": ["One", "Two"],
            "overs": 20,
            "outcome": {"winner": "One"},
            "players": {"One": ["Batter", "Partner"], "Two": ["Bowler"]},
            "registry": {"people": {"Batter": "p1", "Partner": "p2", "Bowler": "p3"}},
        },
        "innings": [{
            "team": "One",
            "overs": [{"over": 0, "deliveries": [
                {**common, "runs": {"batter": 0, "extras": 1, "total": 1}, "extras": {"wides": 1}},
                {**common, "runs": {"batter": 4, "extras": 0, "total": 4, "non_boundary": True},
                 "wickets": [
                     {"player_out": "Partner", "kind": "run out"},
                     {"player_out": "Batter", "kind": "retired hurt"},
                 ]},
            ]}],
        }],
    }


def test_ingest_preserves_repeated_labels_and_wickets(tmp_path, match):
    source = tmp_path / "123.json"
    source.write_text(json.dumps(match), encoding="utf-8")
    database = tmp_path / "test.sqlite"
    assert ingest_match(source, database) == 2

    with closing(sqlite3.connect(database)) as connection:
        assert connection.execute(
            """SELECT delivery_id, actual_delivery, batter_id, total_runs, non_boundary
               FROM deliveries ORDER BY delivery_position"""
        ).fetchall() == [("123:1:0:1", "0.1", "p1", 1, 0), ("123:1:0:2", "0.1", "p1", 4, 1)]
        assert json.loads(connection.execute(
            "SELECT extras_json FROM deliveries WHERE delivery_position = 1"
        ).fetchone()[0]) == {"wides": 1}
        assert connection.execute(
            "SELECT delivery_id, player_out_id, kind FROM wickets ORDER BY wicket_position"
        ).fetchall() == [("123:1:0:2", "p2", "run out"), ("123:1:0:2", "p1", "retired hurt")]
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []

    with pytest.raises(ValueError, match="already in the database"):
        ingest_match(source, database)
    with closing(sqlite3.connect(database)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM deliveries").fetchone() == (2,)


@pytest.mark.parametrize("invalid_field, message", [
    ("runs", "runs and extras do not add up"),
    ("registry", "No registry ID"),
])
def test_invalid_match_rolls_back(tmp_path, match, invalid_field, message):
    ball = match["innings"][0]["overs"][0]["deliveries"][1]
    if invalid_field == "runs":
        ball["runs"]["total"] = 5
    else:
        ball["wickets"][1]["player_out"] = "Not in registry"

    source = tmp_path / "123.json"
    source.write_text(json.dumps(match), encoding="utf-8")
    database = tmp_path / "test.sqlite"
    with pytest.raises(ValueError, match=message):
        ingest_match(source, database)
    with closing(sqlite3.connect(database)) as connection:
        for query in (
            "SELECT COUNT(*) FROM matches",
            "SELECT COUNT(*) FROM players",
            "SELECT COUNT(*) FROM innings",
            "SELECT COUNT(*) FROM deliveries",
            "SELECT COUNT(*) FROM wickets",
        ):
            assert connection.execute(query).fetchone() == (0,)


def test_refuses_out_of_scope_season_before_creating_database(tmp_path, match):
    match["info"]["dates"] = ["2025-03-22"]
    match["info"]["season"] = "2025"
    source = tmp_path / "123.json"
    source.write_text(json.dumps(match), encoding="utf-8")
    database = tmp_path / "test.sqlite"
    with pytest.raises(ValueError, match="development matches"):
        ingest_match(source, database)
    assert not database.exists()
