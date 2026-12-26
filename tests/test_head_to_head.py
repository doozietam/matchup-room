"""Exercise direct pairing against the real development delivery views."""

from contextlib import closing
import sqlite3

import pytest

from app.data import head_to_head, load_bowling_setup
from src.matchup_metrics import ROOT
from test_matchup_metrics import BAT, PEER, PACE, UNKNOWN, ball, match


@pytest.fixture
def pair_database(tmp_path):
    path = tmp_path / "pair.sqlite"
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript((ROOT / "sql/schema.sql").read_text(encoding="utf-8"))
        db.executemany("INSERT INTO players VALUES (?, ?)",
                       [(key, key) for key in (BAT, PEER, PACE, UNKNOWN)])
        match(db, "early")
        ball(db, "early", 1, over=5, runs=4, extras={"noballs": 1}, bowler=UNKNOWN)
        ball(db, "early", 2, over=5, runs=4, non_boundary=1, bowler=UNKNOWN)
        ball(db, "early", 3, over=5, extras={"byes": 1}, wicket=[(BAT, "run out")], bowler=UNKNOWN)
        ball(db, "early", 4, over=6, extras={"wides": 1}, wicket=[(BAT, "stumped")], bowler=UNKNOWN)
        ball(db, "early", 5, over=19, runs=6, bowler=PACE)
        ball(db, "early", 6, over=20, runs=6, bowler=UNKNOWN)
        ball(db, "early", 7, over=19, runs=6, batter=PEER, bowler=UNKNOWN)
        db.execute("UPDATE matches SET team_two = 'Kings XI Punjab' WHERE match_id = 'early'")
        match(db, "later", 2019)
        ball(db, "later", 1, over=0, runs=1, bowler=UNKNOWN)
        ball(db, "later", 2, over=14, extras={"wides": 1}, bowler=UNKNOWN)
        ball(db, "later", 3, over=15, runs=6, bowler=UNKNOWN)
        db.execute("UPDATE matches SET team_one = 'C', team_two = 'Punjab Kings' WHERE match_id = 'later'")
        db.execute("UPDATE innings SET batting_team = 'C' WHERE match_id = 'later'")
        match(db, "short", overs=18)
        match(db, "super", super_over=1)
        match(db, "abandoned", outcome={"result": "no result"})
        for excluded in ("short", "super", "abandoned"):
            ball(db, excluded, 1, runs=6, bowler=UNKNOWN)
    return path


def test_pair_counts_unknown_once_and_keeps_previous_teams(pair_database):
    rows = head_to_head(pair_database, BAT, UNKNOWN, 2018, 2019)
    assert set(rows) == {"powerplay", "middle", "death"}
    assert rows["powerplay"] == {
        "phase": "powerplay", "records": 4, "runs": 9, "balls": 4, "strike_rate": 225,
        "dismissals": 0, "dot_pct": 25, "boundary_pct": 25, "matches": 2, "seasons": 2,
    }
    assert rows["middle"] == {
        "phase": "middle", "records": 2, "runs": 0, "balls": 0, "strike_rate": None,
        "dismissals": 1, "dot_pct": None, "boundary_pct": None, "matches": 0, "seasons": 0,
    }
    assert rows["death"]["balls"] == 1
    assert rows["death"]["runs"] == 6
    earlier = head_to_head(pair_database, BAT, UNKNOWN, 2018, 2018)
    assert "death" not in earlier
    assert earlier["powerplay"]["balls"] == 3
    assert earlier["powerplay"]["matches"] == 1
    assert head_to_head(pair_database, PEER, PACE, 2018, 2024) == {}


def test_bowler_appears_for_fielding_team_and_aliases_share_history(pair_database):
    names, suggestions = load_bowling_setup(pair_database)
    assert names[UNKNOWN] == UNKNOWN
    assert "Kings XI Punjab" not in suggestions
    assert suggestions["Punjab Kings"] == {"season": 2019, "bowlers": [UNKNOWN]}
    assert "A" not in suggestions
