"""E011 expanding-window development backtest, with training locked before scoring."""

import argparse
from collections import Counter
from contextlib import closing
from fractions import Fraction
from itertools import groupby
import json
from statistics import mean

from src.matchup_metrics import ROOT, connect_metrics
from src.trust_rating import rate_contributions


TEST_SEASONS = (2021, 2022, 2023, 2024)
TEST_MINIMUM_BALLS = 12
TRAINING_SQL = ROOT / "sql" / "backtest_training.sql"
OUTCOME_SQL = ROOT / "sql" / "backtest_outcomes.sql"
TRUST_LABELS = ("High", "Medium", "Low", "No clear signal")


def _slice_key(row):
    return row["batter_id"], row["phase"], row["style"]


def _train(db, test_season):
    rows = db.execute(TRAINING_SQL.read_text(encoding="ascii"), {"test_season": test_season})
    candidates = []
    for (batter_id, phase, style), matches in groupby(rows, key=_slice_key):
        rating = rate_contributions(matches)
        raw_flag = rating["raw_weakness_flag"]
        candidates.append({
            "test_season": test_season,
            "batter_id": batter_id, "phase": phase, "style": style,
            "training_balls": rating["balls"], "training_matches": rating["matches"],
            "training_seasons": rating["seasons"], "trust_label": rating["label"],
            "training_raw_gap": rating["raw_gap"], "training_shrunk_gap": rating["shrunk_gap"],
            "raw_flag": raw_flag, "sample_size_flag": raw_flag and rating["meets_minimum_sample"],
            "shrunk_flag": rating["weakness_flag"],
        })
    return candidates


def _score(row):
    if row is None:
        return dict(test_balls=None, future_gap=None, persisted=None,
                    untestable_reason="missing_slice")
    balls = row["balls"]
    if balls < TEST_MINIMUM_BALLS:
        return dict(test_balls=balls, future_gap=None, persisted=None,
                    untestable_reason="insufficient_test_balls")
    if not row["league_balls"] or row["league_runs"] is None:
        return dict(test_balls=balls, future_gap=None, persisted=None,
                    untestable_reason="missing_test_benchmark")
    gap = 100 * (Fraction(row["runs"], balls) - Fraction(row["league_runs"], row["league_balls"]))
    return dict(test_balls=balls, future_gap=float(gap), persisted=gap < 0, untestable_reason=None)


def run_fold(db, test_season):
    """Complete the historical candidate selection and flags before reading outcomes."""
    if test_season not in TEST_SEASONS:
        raise ValueError("E011 test seasons are 2021-2024")
    candidates = _train(db, test_season)
    observations = db.execute(OUTCOME_SQL.read_text(encoding="ascii"), {"test_season": test_season})
    by_slice = {_slice_key(row): row for row in observations}
    return [dict(candidate, **_score(by_slice.get(_slice_key(candidate)))) for candidate in candidates]


def _summary_row(cohort, test_season, method, trust_group, labels, flag_field=None):
    group = [row for row in cohort if labels is None or row["trust_label"] in labels]
    selected = group if flag_field is None else [row for row in group if row[flag_field]]
    tested = [row for row in selected if row["persisted"] is not None]
    reasons = Counter(row["untestable_reason"] for row in selected if row["persisted"] is None)
    persistent = sum(row["persisted"] for row in tested)
    return {
        "test_season": test_season, "method": method, "trust_group": trust_group,
        "candidate_count": len(cohort), "group_candidate_count": len(group),
        "flags": len(selected) if flag_field is not None else None,
        "tested": len(tested), "untestable": len(selected) - len(tested),
        "persistent": persistent, "untestable_reasons": dict(sorted(reasons.items())),
        "flag_coverage": len(selected) / len(cohort) if flag_field and cohort else None,
        "persistence_rate": persistent / len(tested) if tested else None,
        "mean_future_gap": mean(row["future_gap"] for row in tested) if tested else None,
        "diagnostic_only": method == "shrunk_gap" and trust_group == "Low",
    }


def summarize_fold(cohort, test_season):
    groups = [("All", None), *((label, (label,)) for label in TRUST_LABELS)]
    rows = []
    for method, field in (("base_rate", None), ("raw_gap", "raw_flag"),
                          ("sample_size_only", "sample_size_flag")):
        rows.extend(_summary_row(cohort, test_season, method, name, labels, field)
                    for name, labels in groups)
    for name, labels in (("High+Medium", ("High", "Medium")), ("High", ("High",)),
                         ("Medium", ("Medium",)), ("Low", ("Low",))):
        rows.append(_summary_row(cohort, test_season, "shrunk_gap", name, labels, "shrunk_flag"))
    return rows


def run_backtest(db):
    """Return summary and candidate-level records for all approved folds."""
    summary, audit = [], []
    for season in TEST_SEASONS:
        fold = run_fold(db, season)
        summary.extend(summarize_fold(fold, season))
        audit.extend(fold)
    summary.extend(summarize_fold(audit, None))
    return {"summary": summary, "audit": audit}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", default=ROOT / "data" / "development.sqlite")
    parser.add_argument("--include-audit", action="store_true")
    args = parser.parse_args()
    with closing(connect_metrics(args.database)) as db:
        report = run_backtest(db)
    if not args.include_audit:
        del report["audit"]
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
