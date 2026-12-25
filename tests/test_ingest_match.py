from contextlib import closing
from hashlib import sha256
from io import BytesIO
import json
import sqlite3
from zipfile import ZipFile

import pytest

from src import ingest_development
from src.ingest_development import build_development, selected_match_ids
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


def test_batch_accounts_for_files_and_reruns(tmp_path, match, monkeypatch):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    database = tmp_path / "development.sqlite"
    no_play = {**match, "info": {**match["info"], "outcome": {"result": "no result"}}, "innings": []}
    with ZipFile(raw_dir / "2024_male_json.zip", "w") as archive:
        archive.writestr("README.txt", "\n".join([
            "2024-03-22 - club - IPL - male - 1 - One vs Two",
            "2024-03-23 - club - IPL - male - 2 - One vs Two",
            "2024-03-24 - club - IPL - male - 3 - One vs Two",
            "2024-03-25 - club - Other - male - 4 - One vs Two",
        ]))
        archive.writestr("1.json", json.dumps(match))
        archive.writestr("2.json", json.dumps(no_play))
        archive.writestr("3.json", "{malformed")
        archive.writestr("4.json", "not to be opened")
    monkeypatch.setitem(ingest_development.ARCHIVE_SHA256, 2024,
                        sha256((raw_dir / "2024_male_json.zip").read_bytes()).hexdigest())

    for expected in ("imported", "unchanged"):
        report, = build_development([2024], raw_dir, database)
        assert [(row["match_id"], row["status"]) for row in report["files"]] == [
            ("1", expected), ("2", "excluded_no_play"), ("3", "failed"),
        ]
        assert not (raw_dir / "2024" / "4.json").exists()
        with closing(sqlite3.connect(database)) as connection:
            assert connection.execute("SELECT COUNT(*) FROM matches").fetchone() == (1,)
            assert connection.execute("SELECT COUNT(*) FROM deliveries").fetchone() == (2,)


def test_archive_preflight_rejects_cached_mismatch_before_ingestion(tmp_path, monkeypatch):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    database = tmp_path / "development.sqlite"
    (raw_dir / "2023_male_json.zip").write_bytes(b"pinned input")
    (raw_dir / "2024_male_json.zip").write_bytes(b"different input")
    monkeypatch.setitem(ingest_development.ARCHIVE_SHA256, 2023, sha256(b"pinned input").hexdigest())

    verified, rejected = build_development([2023, 2024], raw_dir, database)
    assert verified["files"] == []
    assert "2024 development archive checksum mismatch" in rejected["archive_error"]
    assert not database.exists()
    assert not (raw_dir / "2023").exists()


def test_changed_download_is_not_cached(tmp_path, monkeypatch):
    monkeypatch.setattr(ingest_development, "urlopen", lambda *_args, **_kwargs: BytesIO(b"changed"))
    with pytest.raises(ValueError, match="checksum mismatch: expected .* found"):
        ingest_development.download_archive(2024, tmp_path)
    assert not (tmp_path / "2024_male_json.zip").exists()


def test_changed_match_cannot_replace_existing_rows(tmp_path, match):
    source = tmp_path / "123.json"
    database = tmp_path / "test.sqlite"
    source.write_text(json.dumps(match), encoding="utf-8")
    ingest_match(source, database)
    match["innings"][0]["overs"][0]["deliveries"][1]["runs"] = {
        "batter": 6, "extras": 0, "total": 6,
    }
    source.write_text(json.dumps(match), encoding="utf-8")
    with pytest.raises(ValueError, match="different checksum"):
        ingest_match(source, database, skip_identical=True)
    with closing(sqlite3.connect(database)) as connection:
        assert connection.execute("SELECT SUM(total_runs) FROM deliveries").fetchone() == (5,)


@pytest.mark.parametrize("rows", [
    ["2025-03-22 - club - IPL - male - 1 - One vs Two"],
    ["2024-03-22 - club - IPL - male - 1 - One vs Two"] * 2,
])
def test_archive_index_rejects_wrong_year_and_duplicate_ids(tmp_path, rows):
    with ZipFile(tmp_path / "matches.zip", "w") as archive:
        archive.writestr("README.txt", "\n".join(rows))
    with ZipFile(tmp_path / "matches.zip") as archive:
        with pytest.raises(ValueError):
            selected_match_ids(archive, 2024)
