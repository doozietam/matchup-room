from contextlib import closing
import sqlite3

import pytest

from src.backtest import _score, run_backtest, run_fold, summarize_fold


@pytest.fixture
def db():
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.row_factory = sqlite3.Row
        connection.executescript("""
            CREATE TABLE matchup_match(mode, season, match_id, batter_id, phase, style, runs, balls);
            CREATE TABLE matchup_league_season(mode, season, phase, style, runs, balls);
            CREATE TABLE matchup_season(mode, season, batter_id, phase, style, runs, balls);
        """)
        yield connection


def benchmark(db, season, *, runs=100, mode="preseason"):
    db.execute("INSERT INTO matchup_league_season VALUES (?, ?, 'middle', 'pace', ?, 100)",
               (mode, season, runs))


def history(db, season, batter, *, runs=6, balls=12, mode="preseason"):
    db.execute("INSERT INTO matchup_match VALUES (?, ?, ?, ?, 'middle', 'pace', ?, ?)",
               (mode, season, f"{batter}-{season}", batter, runs, balls))


def outcomes(db, season, batter, *, runs=7, balls=12, mode="preseason"):
    db.execute("INSERT INTO matchup_season VALUES (?, ?, ?, 'middle', 'pace', ?, ?)",
               (mode, season, batter, runs, balls))


def test_expanding_windows_train_before_scoring(db):
    for year in range(2018, 2025):
        benchmark(db, year)
        history(db, year, "batter")
        outcomes(db, year, "batter")
    output = run_backtest(db)
    assert [row["test_season"] for row in output["audit"]] == [2021, 2022, 2023, 2024]
    assert [row["training_balls"] for row in output["audit"]] == [36, 48, 60, 72]
    assert all(row["persisted"] for row in output["audit"])
    assert all(not row["sample_size_flag"] for row in output["audit"])
    for year in (2020, 2025, 2026):
        with pytest.raises(ValueError, match="2021-2024"):
            run_fold(db, year)


def test_test_data_cannot_change_historical_candidates_flags_or_trust(db):
    for year in (2018, 2019, 2020, 2021, 2022):
        benchmark(db, year)
    history(db, 2018, "batter")
    history(db, 2019, "batter")
    history(db, 2020, "batter")
    history(db, 2018, "retrospective-only", mode="retrospective")
    benchmark(db, 2018, mode="retrospective")
    outcomes(db, 2021, "batter")
    outcomes(db, 2021, "retrospective-only")

    before, = run_fold(db, 2021)
    assert before["batter_id"] == "batter" and before["persisted"]
    db.execute("UPDATE matchup_league_season SET runs = 75 WHERE season = 2021")
    db.execute("UPDATE matchup_season SET runs = 24 WHERE season = 2021")
    history(db, 2021, "batter", runs=999)
    history(db, 2021, "new-test-batter", runs=0, balls=300)
    outcomes(db, 2021, "new-test-batter")
    after, = run_fold(db, 2021)
    history_keys = [key for key in before if key.startswith("training_")
                    or key.endswith("_flag") or key in {"batter_id", "phase", "style", "trust_label"}]
    assert {key: before[key] for key in history_keys} == {key: after[key] for key in history_keys}
    assert after["persisted"] is False and after["future_gap"] == 125
    history(db, 2022, "batter", runs=999)
    outcomes(db, 2022, "batter")
    assert run_fold(db, 2021) == [after]


@pytest.mark.parametrize("row,reason", [
    (None, "missing_slice"),
    (dict(balls=11, runs=1, league_runs=100, league_balls=100), "insufficient_test_balls"),
    (dict(balls=12, runs=1, league_runs=None, league_balls=None), "missing_test_benchmark"),
    (dict(balls=12, runs=1, league_runs=0, league_balls=0), "missing_test_benchmark"),
])
def test_untestable_reasons(row, reason):
    result = _score(row)
    assert result["untestable_reason"] == reason
    assert result["persisted"] is result["future_gap"] is None


def test_twelve_balls_can_be_scored_and_zero_is_not_persistent():
    row = dict(balls=12, runs=9, league_runs=75, league_balls=100)
    assert _score(row)["persisted"] is False
    assert _score(row)["future_gap"] == 0
    assert _score(dict(row, runs=8))["persisted"] is True
    assert _score(dict(row, runs=0, league_runs=0))["future_gap"] == 0


def test_common_denominator_diagnostics_and_missing_values():
    def case(label, gap, *, raw=False, sample=False, shrunk=False):
        return dict(trust_label=label, future_gap=gap, persisted=None if gap is None else gap < 0,
                    raw_flag=raw, sample_size_flag=sample, shrunk_flag=shrunk,
                    untestable_reason="missing_slice" if gap is None else None)

    cohort = [
        case("High", -20, raw=True, sample=True, shrunk=True),
        case("Medium", 10, raw=True, sample=True, shrunk=True),
        case("Medium", None, raw=True, sample=True, shrunk=True),
        case("Low", -5, raw=True, shrunk=True),
        case("No clear signal", -5, raw=True, sample=True),
        case("No clear signal", 0),
    ]
    rows = {(r["method"], r["trust_group"]): r for r in summarize_fold(cohort, 2021)}
    base = rows["base_rate", "All"]
    assert (base["candidate_count"], base["tested"], base["untestable"], base["persistent"]) == (6, 5, 1, 3)
    assert base["flags"] is base["flag_coverage"] is None
    assert base["persistence_rate"] == 3 / 5
    raw = rows["raw_gap", "All"]
    size = rows["sample_size_only", "All"]
    main = rows["shrunk_gap", "High+Medium"]
    assert [r["flags"] for r in (raw, size, main)] == [5, 4, 3]
    assert main["flag_coverage"] == 3 / 6
    assert main["persistence_rate"] == 1 / 2
    assert main["mean_future_gap"] == -5
    assert main["untestable_reasons"] == {"missing_slice": 1}
    low = rows["shrunk_gap", "Low"]
    assert low["diagnostic_only"] and low["flags"] == 1
    assert all(r["flags"] is None or r["flags"] == r["tested"] + r["untestable"] for r in rows.values())

    empty = summarize_fold([], None)
    assert all(r["persistence_rate"] is r["mean_future_gap"] is r["flag_coverage"] is None for r in empty)
    untested = summarize_fold([cohort[2]], 2021)
    assert all(r["persistence_rate"] is r["mean_future_gap"] is None for r in untested)
