from contextlib import closing
import json
import sqlite3

import pytest

from src.matchup_metrics import ROOT, connect_metrics, install_metrics, summarize
from src.trust_rating import rate_before_season, rate_matchup


BAT, PEER, PACE, SPIN, UNKNOWN = ("a0000001", "a0000002", "b0000001", "b0000002", "b0000003")


def label(player, style, season=None, source_date="2017-01-01"):
    row = {"player_id": player, "style": style, "source_date": source_date,
           "source_url": "https://en.wikipedia.org/w/index.php?oldid=1"}
    if season is not None:
        row["season"] = season
    return row


@pytest.fixture
def db():
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.row_factory = sqlite3.Row
        connection.executescript((ROOT / "sql" / "schema.sql").read_text())
        connection.executemany("INSERT INTO players VALUES (?, ?)",
                               [(p, p) for p in (BAT, PEER, PACE, SPIN, UNKNOWN)])
        install_metrics(connection, {
            "seed_version": "e008-public-v1",
            "retrospective": [label(PACE, "pace"), label(SPIN, "spin")],
            "preseason": [label(PACE, "pace", 2018, "2018-04-07"),
                          label(SPIN, "spin", 2018),
                          label(PACE, "pace", 2019), label(SPIN, "spin", 2019)],
        })
        yield connection


def match(db, name, season=2018, *, overs=20, outcome=None, target=None, super_over=0):
    db.execute("INSERT INTO matches VALUES (?, ?, ?, 'A', 'B', ?, ?, 'hash')",
               (name, str(season), f"{season}-04-07", overs, json.dumps(outcome or {})))
    innings(db, name, 1, target=target, super_over=super_over)


def innings(db, name, number, *, target=None, super_over=0):
    db.execute("INSERT INTO innings VALUES (?, ?, 'A', ?, ?, '{}')",
               (name, number, super_over, json.dumps(target) if target else None))


def ball(db, match_id, n, *, over=0, runs=0, extras=None, wicket=(), batter=BAT,
         bowler=PACE, non_boundary=0, innings_number=1):
    extras = extras or {}
    delivery_id = f"{match_id}/{innings_number}/{n}"
    extra_runs = sum(extras.values())
    db.execute("INSERT INTO deliveries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
               (delivery_id, match_id, innings_number, over, n, f"{over}.1", batter, bowler,
                PEER, runs, extra_runs, runs + extra_runs, json.dumps(extras), non_boundary))
    db.executemany("INSERT INTO wickets VALUES (?, ?, ?, ?)",
                   [(delivery_id, i, player, kind)
                    for i, (player, kind) in enumerate(wicket, 1)])


def test_scoring_edge_cases_and_coverage(db):
    match(db, "normal")
    ball(db, "normal", 1, extras={"wides": 1}, wicket=[(BAT, "stumped")])
    ball(db, "normal", 2, extras={"noballs": 1})
    ball(db, "normal", 3, runs=4, extras={"noballs": 1})
    ball(db, "normal", 4, runs=4, non_boundary=1)
    ball(db, "normal", 5, extras={"byes": 1}, wicket=[(PEER, "run out"), (BAT, "retired hurt")])
    ball(db, "normal", 6, wicket=[(BAT, "caught")])
    ball(db, "normal", 7, runs=6)
    ball(db, "normal", 8, runs=6, bowler=UNKNOWN)

    result, = summarize(db, BAT)
    assert [result[k] for k in ("delivery_records", "runs", "balls", "dots", "boundaries",
                               "dismissals", "matches", "seasons")] == [7, 14, 6, 3, 2, 2, 1, 1]
    assert result["strike_rate"] == pytest.approx(100 * 14 / 6)
    assert result["batter_dot_pct"] == 50
    assert result["boundary_pct"] == pytest.approx(100 / 3)
    assert result["personal_strike_rate"] is None
    coverage = db.execute("SELECT * FROM matchup_coverage WHERE mode='retrospective'").fetchone()
    assert tuple(coverage)[2:] == (8, 1, 7, 1)


def test_wide_only_match_has_wicket_without_rates_or_sample(db):
    match(db, "wide")
    ball(db, "wide", 1, extras={"wides": 1}, wicket=[(BAT, "stumped")])
    result, = summarize(db, BAT)
    assert (result["balls"], result["matches"], result["seasons"], result["dismissals"]) == (0, 0, 0, 1)
    for rate in ("strike_rate", "batter_dot_pct", "boundary_pct",
                 "benchmark_strike_rate", "raw_gap", "personal_strike_rate"):
        assert result[rate] is None


@pytest.mark.parametrize("kind", ("bowled", "caught", "caught and bowled", "lbw", "stumped", "hit wicket"))
def test_all_bowler_credited_wicket_kinds(db, kind):
    match(db, "normal")
    ball(db, "normal", 1, wicket=[(BAT, kind)])
    # A wicket record that names the other batter must not credit the striker.
    ball(db, "normal", 2, wicket=[(PEER, kind)])
    assert summarize(db, BAT)[0]["dismissals"] == 1


def test_phases_shortened_innings_and_no_results(db):
    match(db, "full", target={"overs": 20, "runs": 3})
    for n, over in enumerate((0, 5, 6, 14, 15, 19, 20), 1):
        ball(db, "full", n, over=over)
    match(db, "ordinary", target={"overs": 20, "runs": 1})
    ball(db, "ordinary", 1, runs=1)
    match(db, "short", overs=18)
    match(db, "chase", target={"overs": 15, "runs": 5})
    match(db, "1136566")
    match(db, "super", super_over=1)
    match(db, "no-result", outcome={"result": "no result"})
    match(db, "abandoned", outcome={"result": "abandoned"})
    for excluded in ("short", "chase", "1136566", "super", "no-result", "abandoned"):
        ball(db, excluded, 1, runs=6)
    # A full first innings is retained if only the chase has a reduced quota.
    match(db, "revised-chase")
    innings(db, "revised-chase", 2, target={"overs": 15, "runs": 10})
    ball(db, "revised-chase", 1)
    ball(db, "revised-chase", 1, innings_number=2)

    assert [(r["phase"], r["balls"]) for r in summarize(db, BAT)] == [
        ("powerplay", 4), ("middle", 2), ("death", 2)
    ]


def test_season_weighting_pooled_personal_and_history_cutoff(db):
    match(db, "one", 2018)
    match(db, "two", 2019)
    match(db, "other-only", 2020)
    for n, (runs, batter) in enumerate(((4, BAT), (0, BAT), (2, PEER), (0, PEER)), 1):
        ball(db, "one", n, runs=runs, batter=batter)
    for n, batter in enumerate((BAT, BAT, BAT, PEER), 1):
        ball(db, "two", n, runs=1, batter=batter)
    ball(db, "one", 5, runs=2, bowler=SPIN)
    ball(db, "two", 5, runs=2, bowler=SPIN)
    ball(db, "two", 6, bowler=SPIN)
    ball(db, "other-only", 1, runs=6, bowler=SPIN)

    def pace(**kwargs):
        return next(r for r in summarize(db, BAT, **kwargs) if r["style"] == "pace")

    row = pace()
    assert (row["balls"], row["matches"], row["seasons"], row["expected_runs"]) == (5, 2, 2, 6)
    assert (row["benchmark_strike_rate"], row["raw_gap"]) == (120, 20)
    assert row["personal_balls"] == 3
    assert row["personal_seasons"] == 2
    assert row["personal_strike_rate"] == pytest.approx(400 / 3)

    # Same-day evidence cannot make 2018 pace known, and a future delivery
    # cannot affect either the 2019 pooled benchmark or its personal comparison.
    historical = dict(pace(mode="preseason", last_season=2019))
    assert historical["balls"] == 3
    assert historical["personal_balls"] == 2
    assert db.execute("""
        SELECT unknown_deliveries FROM matchup_coverage
        WHERE mode='preseason' AND season=2018
    """).fetchone()[0] == 4
    ball(db, "other-only", 2, runs=6, batter=PEER)
    assert dict(pace(mode="preseason", last_season=2019)) == historical


def test_public_seed_does_not_use_persistent_private_style(tmp_path):
    path = tmp_path / "test.sqlite"
    with closing(sqlite3.connect(path)) as local:
        local.executescript((ROOT / "sql" / "schema.sql").read_text())
        local.executescript("""
            CREATE TABLE bowling_styles_retrospective(player_id, style);
            INSERT INTO bowling_styles_retrospective VALUES ('b0000003', 'spin');
        """)
        match(local, "normal")
        ball(local, "normal", 1, bowler=UNKNOWN)
        local.commit()
    with closing(connect_metrics(path)) as public:
        assert summarize(public, BAT) == []
        row = public.execute("SELECT unknown_deliveries FROM matchup_coverage WHERE mode='retrospective'").fetchone()
        assert row[0] == 1


def test_historical_trust_uses_only_preseason_data_strictly_before_test_season(db):
    match(db, "early", 2018)
    ball(db, "early", 1, runs=6)
    match(db, "training", 2019)
    ball(db, "training", 1)
    ball(db, "training", 2, runs=6, batter=PEER)
    baseline = rate_before_season(db, BAT, "powerplay", "pace", test_season=2020)
    assert baseline["mode"] == "preseason"
    assert baseline["last_season"] == 2019
    assert (baseline["balls"], baseline["expected_runs"], baseline["raw_gap"]) == (1, 3, -300)
    retrospective = rate_matchup(db, BAT, "powerplay", "pace", last_season=2019)
    assert retrospective["balls"] == 2  # 2018 pace was not known before the season.

    for season in (2020, 2021):
        db.execute("INSERT INTO matchup_public_styles VALUES (?, ?, 'pace', '2019-12-31')",
                   (PACE, season))
        match(db, f"future-{season}", season)
        ball(db, f"future-{season}", 1, runs=6)
        ball(db, f"future-{season}", 2, runs=4, batter=PEER)
        assert rate_before_season(db, BAT, "powerplay", "pace", test_season=2020) == baseline
    with pytest.raises(ValueError, match="development test season"):
        rate_before_season(db, BAT, "powerplay", "pace", test_season=2025)
