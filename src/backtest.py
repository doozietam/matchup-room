"""E011 expanding-window development backtest, with training locked before scoring."""

import argparse
from collections import Counter
from contextlib import closing
from fractions import Fraction
from hashlib import file_digest, sha256
from itertools import groupby
import json
from pathlib import Path
from statistics import mean
from tempfile import NamedTemporaryFile

from src.matchup_metrics import ROOT, SEED, connect_metrics
from src.trust_rating import rate_contributions


TEST_SEASONS = (2021, 2022, 2023, 2024)
TEST_MINIMUM_BALLS = 12
TRAINING_SQL = ROOT / "sql" / "backtest_training.sql"
OUTCOME_SQL = ROOT / "sql" / "backtest_outcomes.sql"
TRUST_LABELS = ("High", "Medium", "Low", "No clear signal")
REPORT_PATH = ROOT / "data" / "reports" / "development_backtest.json"


def report_identity(database):
    """Identify the local snapshot and method that produced a report."""
    with Path(database).open("rb") as stream:
        database_hash = file_digest(stream, "sha256").hexdigest()
    method = sha256()
    for relative in ("src/matchup_metrics.py", "src/map_bowling_styles.py", "src/trust_rating.py", "src/backtest.py",
                     "sql/matchup_metrics.sql", "sql/backtest_training.sql", "sql/backtest_outcomes.sql"):
        method.update((ROOT / relative).read_bytes().replace(b"\r\n", b"\n"))
    return {"format": 1, "database_sha256": database_hash,
            "seed_sha256": sha256(SEED.read_bytes()).hexdigest(), "method_sha256": method.hexdigest()}


def _write_report(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                            suffix=".tmp", delete=False) as stream:
        pending = Path(stream.name)
    try:
        pending.write_text(payload + "\n", encoding="utf-8")
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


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
    parser.add_argument("--output", type=Path, nargs="?", const=REPORT_PATH,
                        help="write a local provenance-checked report instead of printing it")
    args = parser.parse_args()
    identity = report_identity(args.database) if args.output is not None else None
    with closing(connect_metrics(args.database)) as db:
        report = run_backtest(db)
    if not args.include_audit:
        del report["audit"]
    if args.output is None:
        print(json.dumps(report, indent=2))
        return
    if report_identity(args.database) != identity:
        raise RuntimeError("Inputs changed during the backtest; rebuild the report.")
    report["provenance"] = identity
    _write_report(args.output, json.dumps(report, indent=2))
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
