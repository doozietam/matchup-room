from fractions import Fraction

import pytest

from src import trust_rating as trust


def contribution(season, match_id, balls, runs, league_runs=100, league_balls=100):
    return dict(season=season, match_id=match_id, balls=balls, runs=runs,
                league_runs=league_runs, league_balls=league_balls)


def test_exact_shrink_boundary_and_flag_precedence(monkeypatch):
    monkeypatch.setattr(trust, "_bootstrap", lambda *_: (Fraction(-35), Fraction(-5)))
    # 40 benchmarked balls and 30 actual runs at a league SR of 100.
    rows = [contribution(2019 + i % 2, i, 4, 3) for i in range(10)]
    exact = trust.rate_contributions(rows)
    assert (exact["raw_gap"], exact["shrunk_gap"], exact["weakness_flag"]) == (-25, -10, True)
    assert exact["label"] == "Medium"
    rows[0]["runs"] += 1
    above = trust.rate_contributions(rows)
    assert not above["weakness_flag"]
    assert above["label"] == "No clear signal"
    assert "not proof of strength" in above["reasons"][0]

    low = trust.rate_contributions([contribution(2019, 1, 20, 0)])
    assert low["label"] == "Low" and low["weakness_flag"] and low["diagnostic_only"]
    assert "do not recommend action" in low["reasons"][0]
    assert trust.rate_contributions([contribution(2019, 1, 5, 5)])["label"] == "Low"


@pytest.mark.parametrize("counts, failed", [
    ((29, 10, 2), "need 30"),
    ((30, 9, 2), "need 10"),
    ((30, 10, 1), "need 2"),
])
def test_each_minimum_sample_gate(counts, failed):
    label, reasons = trust._label(True, *counts, 0, 0, None)
    assert label == "Low" and any(failed in reason for reason in reasons)


def test_raw_rule_flags_exact_boundary_but_not_a_gap_rounded_to_it():
    exact = trust.rate_contributions([contribution(2019, 1, 10, 9)])
    above = trust.rate_contributions([contribution(2019, 1, 10001, 9001)])
    assert exact["raw_gap"] == -10 and exact["raw_weakness_flag"]
    assert round(above["raw_gap"], 2) == -10 and not above["raw_weakness_flag"]


@pytest.mark.parametrize("balls,qualifying,negative,interval,label,reason", [
    (90, 3, 2, (-30, -1), "High", "2/3"),
    (89, 3, 2, (-30, -1), "Medium", "requires 90"),
    (90, 2, 2, (-30, -1), "Medium", "requires 3"),
    (90, 3, 1, (-30, -1), "Medium", "two thirds"),
    (90, 3, 2, (-30, 0), "Medium", "strictly below zero"),
    (90, 3, 2, None, "Medium", "interval unavailable"),
])
def test_high_criteria(balls, qualifying, negative, interval, label, reason):
    got, reasons = trust._label(True, balls, 10, 3, qualifying, negative, interval)
    assert got == label and any(reason in item for item in reasons)


def test_unavailable_zero_and_unbenchmarked_balls():
    rows = [contribution(2018, 1, 0, 0), contribution(2019, 2, 45, 30, None, None)]
    missing = trust.rate_contributions(rows)
    assert missing["label"] == "Unavailable"
    assert missing["raw_gap"] is missing["shrunk_gap"] is missing["weakness_flag"] is None
    assert missing["interval"] is None and missing["interval_reason"]
    assert (missing["balls"], missing["matches"], missing["seasons"], missing["excluded_balls"]) == (
        0, 0, 0, 45
    )
    rows.append(contribution(2020, 3, 10, 5))
    partial = trust.rate_contributions(rows)
    assert (partial["balls"], partial["matches"], partial["seasons"]) == (10, 1, 1)
    assert partial["raw_gap"] == -50


def test_consistency_uses_only_qualifying_seasons_and_exact_zero_is_not_negative():
    rows = [
        contribution(2018, 1, 9, 0), contribution(2019, 2, 10, 7),
        contribution(2020, 3, 10, 0, 0, 100), contribution(2021, 4, 10, 9),
    ]
    result = trust.rate_contributions(rows)
    assert result["qualifying_seasons"] == 3
    assert result["negative_qualifying_seasons"] == 2
    assert [s["qualifies"] for s in result["season_details"]] == [False, True, True, True]


def test_bootstrap_reproducible_even_when_input_order_changes():
    rows = [
        contribution(2018, 1, 5, 2), contribution(2018, 2, 20, 18),
        contribution(2019, 3, 10, 1, 120), contribution(2019, 4, 15, 12, 120),
    ]
    result = trust.rate_contributions(rows)
    assert result == trust.rate_contributions(reversed(rows))
    assert result["interval"][0] < result["raw_gap"] < result["interval"][1]


def test_bootstrap_preserves_seasons_and_fixes_single_match_strata(monkeypatch):
    calls = []

    class FirstMatchDraw:
        def __init__(self, seed):
            assert seed == 42

        def choices(self, group, *, k):
            calls.append((tuple(row["season"] for row in group), k))
            return [group[0]] * k

    monkeypatch.setattr(trust, "Random", FirstMatchDraw)
    rows = [
        contribution(2018, 1, 5, 0), contribution(2018, 2, 20, 18),
        contribution(2019, 3, 10, 4, 120),
    ]
    result = trust.rate_contributions(rows)
    assert calls == [((2018, 2018), 2)] * 2000
    # Two copies of the first 2018 match plus the fixed 2019 match.
    assert result["interval"] == (-90, -90)


def test_linear_percentile_interpolation():
    values = [Fraction(-10), Fraction(10)]
    assert trust._percentile(values, 5) == -9
    assert trust._percentile(values, 95) == 9
