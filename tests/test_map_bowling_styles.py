from contextlib import closing
from copy import deepcopy
import sqlite3

import pytest

from src.map_bowling_styles import coverage, load_mapping


A, B = "01234567", "89abcdef"
URL = "https://example.org/source"


@pytest.fixture
def database():
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            CREATE TABLE players(player_id TEXT PRIMARY KEY);
            CREATE TABLE matches(match_id TEXT PRIMARY KEY, match_date TEXT,
                                 outcome_json TEXT, scheduled_overs INTEGER);
            CREATE TABLE innings(match_id TEXT, innings_number INTEGER,
                                 super_over INTEGER, target_json TEXT);
            CREATE TABLE deliveries(delivery_id TEXT PRIMARY KEY, match_id TEXT,
                                    innings_number INTEGER, bowler_id TEXT);
            INSERT INTO players VALUES ('01234567'), ('89abcdef');
            INSERT INTO matches VALUES ('a','2018-04-07','{}',20),
                ('b','2019-03-23','{}',20), ('future','2025-01-01','{}',20);
            INSERT INTO innings VALUES ('a',1,0,NULL),('b',1,0,NULL),('future',1,0,NULL);
            INSERT INTO deliveries VALUES ('a1','a',1,'01234567'), ('a2','a',1,'01234567'),
                ('b1','b',1,'01234567'), ('b2','b',1,'89abcdef'), ('f1','future',1,'01234567');
        """)
        yield db


@pytest.fixture
def bundle():
    known = dict(player_id=A, style="pace", arm="left", subtype="left-arm pace",
                 source_date="2018-12-01", source_url=URL)
    unknown = dict(player_id=B, style="unknown", note="Conflicting evidence")
    return {
        "retrospective": [known, unknown],
        "preseason": [
            dict(player_id=A, season=2018, style="unknown", note="No earlier source"),
            dict(known, season=2019),
            dict(unknown, season=2019),
        ],
    }


def test_views_keep_counts_and_early_unknown_despite_later_label(database, bundle):
    for _ in range(2):
        load_mapping(database, bundle)
        assert coverage(database) == [
            ("2018", 2, 2, 2, 2, 0),
            ("2019", 2, 2, 1, 1, 1),
        ]
        assert database.execute("SELECT COUNT(*) FROM deliveries").fetchone() == (5,)
        assert database.execute("""
            SELECT arm, subtype, note FROM bowling_styles_preseason WHERE player_id=?
        """, (B,)).fetchone() == (None, None, "Conflicting evidence")


@pytest.mark.parametrize("table", ["retrospective", "preseason"])
def test_duplicate_keys_rejected(database, bundle, table):
    bundle[table].append(dict(bundle[table][0]))
    with pytest.raises(ValueError, match="Duplicate"):
        load_mapping(database, bundle)


@pytest.mark.parametrize("date", ["2019-03-23", "2019-03-24"])
def test_later_or_same_day_evidence_cannot_overwrite_a_valid_map(database, bundle, date):
    load_mapping(database, bundle)
    invalid = deepcopy(bundle)
    invalid["preseason"][1]["source_date"] = date
    with pytest.raises(ValueError, match="before the cutoff"):
        load_mapping(database, invalid)
    assert database.execute("""
        SELECT source_date FROM bowling_styles_preseason WHERE season=2019 AND player_id=?
    """, (A,)).fetchone() == ("2018-12-01",)


@pytest.mark.parametrize("change", [
    {"style": "unknown", "arm": "left", "note": "Unknown"},
    {"style": "spin", "arm": "left", "subtype": "leg spin"},
    {"style": "pace", "source_url": None},
    {"style": "pace", "source_date": "2025-01-01"},
])
def test_invalid_style_or_provenance_rejected(database, bundle, change):
    bundle["retrospective"][0].update(change)
    with pytest.raises(ValueError):
        load_mapping(database, bundle)


def test_missing_player_season_rejected(database, bundle):
    bundle["preseason"].pop()
    with pytest.raises(ValueError, match="exactly match"):
        load_mapping(database, bundle)


def test_public_seed_expands_unknowns_without_backfill(database, bundle):
    dated = dict(bundle["retrospective"][0],
                 source_url="https://en.wikipedia.org/w/index.php?oldid=1")
    public = {"seed_version": "e008-public-v1", "retrospective": [dated],
              "preseason": [dict(dated, season=2019)]}
    load_mapping(database, public)
    assert coverage(database) == [("2018", 2, 2, 2, 2, 0), ("2019", 2, 2, 1, 1, 1)]
    assert database.execute("""
        SELECT style, note FROM bowling_styles_preseason WHERE player_id=? AND season=2018
    """, (A,)).fetchone() == ("unknown", "No applicable evidence included in public seed v1")


@pytest.mark.parametrize("change, message", [
    ({"player_id": "12345678"}, "outside"),
    ({"source_url": "https://example.org/restricted"}, "Wikipedia revision"),
    ({"source_date": "2019-03-23"}, "before the cutoff"),
])
def test_public_seed_rejects_invalid_rows(database, bundle, change, message):
    dated = dict(bundle["retrospective"][0], season=2019,
                 source_url="https://en.wikipedia.org/w/index.php?oldid=1")
    dated.update(change)
    public = {"seed_version": "e008-public-v1", "retrospective": [], "preseason": [dated]}
    with pytest.raises(ValueError, match=message):
        load_mapping(database, public)
