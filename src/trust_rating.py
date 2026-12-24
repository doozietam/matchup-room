"""E010 development-only trust ratings for one batter / phase / style slice."""

import argparse
from collections import defaultdict
from contextlib import closing
from fractions import Fraction
import json
from random import Random

from src.matchup_metrics import ROOT, connect_metrics


SHRINKAGE_BALLS = 60
WEAKNESS_THRESHOLD = -10
BOOTSTRAP_DRAWS = 2000
BOOTSTRAP_SEED = 42
MINIMUM_BALLS = 30
MINIMUM_MATCHES = 10
MINIMUM_SEASONS = 2
CONTRIBUTIONS = ROOT / "sql" / "trust_contributions.sql"


def _percentile(sorted_values, numerator):
    """Linearly interpolate at the requested integer percentile."""
    index, remainder = divmod((len(sorted_values) - 1) * numerator, 100)
    if remainder == 0:
        return sorted_values[index]
    return sorted_values[index] + Fraction(remainder, 100) * (
        sorted_values[index + 1] - sorted_values[index]
    )


def _bootstrap(groups, benchmarks):
    """Sample the original number of whole matches in each season."""
    if not groups:
        return None
    rng = Random(BOOTSTRAP_SEED)
    draws = []
    for _ in range(BOOTSTRAP_DRAWS):
        balls = 0
        residual = Fraction(0)
        for season, matches in groups.items():
            sample = matches if len(matches) == 1 else rng.choices(matches, k=len(matches))
            season_balls = sum(match["balls"] for match in sample)
            season_runs = sum(match["runs"] for match in sample)
            residual += season_runs - season_balls * benchmarks[season]
            balls += season_balls
        if balls:
            draws.append(100 * residual / balls)
    if len(draws) != BOOTSTRAP_DRAWS:
        return None
    draws.sort()
    return _percentile(draws, 5), _percentile(draws, 95)


def _minimum_failures(balls, matches, seasons):
    minimum_failures = []
    if balls < MINIMUM_BALLS:
        minimum_failures.append(f"{balls} benchmarked balls; need {MINIMUM_BALLS}")
    if matches < MINIMUM_MATCHES:
        minimum_failures.append(f"{matches} distinct benchmarked matches; need {MINIMUM_MATCHES}")
    if seasons < MINIMUM_SEASONS:
        minimum_failures.append(f"{seasons} benchmarked seasons; need {MINIMUM_SEASONS}")
    return minimum_failures


def _label(flag, balls, matches, seasons, qualifying, negative, interval):
    if flag is None:
        return "Unavailable", ["No balls faced with a valid benchmark."]

    minimum_failures = _minimum_failures(balls, matches, seasons)
    if minimum_failures:
        return "Low", ["Not enough evidence; do not recommend action.", *minimum_failures]
    if not flag:
        return "No clear signal", [
            "Minimum sample met, but shrunk gap did not reach -10. This is not proof of strength."
        ]

    high_failures = []
    if balls < 90:
        high_failures.append(f"{balls} benchmarked balls; High requires 90")
    if qualifying < 3:
        high_failures.append(f"{qualifying} qualifying seasons; High requires 3")
    if not qualifying or 3 * negative < 2 * qualifying:
        high_failures.append(f"{negative}/{qualifying} qualifying seasons below league; need two thirds")
    if interval is None:
        high_failures.append("90% raw-gap interval unavailable")
    elif interval[1] >= 0:
        high_failures.append("90% raw-gap interval is not strictly below zero")
    if high_failures:
        return "Medium", ["Weakness threshold and minimum sample met.", *high_failures]
    return "High", [
        f"Weakness threshold met with {balls} benchmarked balls and {qualifying} qualifying seasons.",
        f"{negative}/{qualifying} qualifying seasons below league; 90% raw-gap interval below zero.",
    ]


def rate_contributions(rows):
    """Rate one slice from its whole-match totals and same-season benchmarks."""
    groups = defaultdict(list)
    benchmarks = {}
    excluded_balls = 0
    for row in sorted(rows, key=lambda row: (row["season"], row["match_id"])):
        if not row["balls"]:
            continue
        if not row["league_balls"] or row["league_runs"] is None:
            excluded_balls += row["balls"]
            continue
        season = row["season"]
        benchmarks[season] = Fraction(row["league_runs"], row["league_balls"])
        groups[season].append(row)

    by_season = []
    balls = runs = qualifying = negative = 0
    expected = Fraction(0)
    for season, matches in groups.items():
        season_balls = sum(row["balls"] for row in matches)
        season_runs = sum(row["runs"] for row in matches)
        season_expected = season_balls * benchmarks[season]
        season_gap = 100 * (season_runs - season_expected) / season_balls
        qualifies = season_balls >= 10
        qualifying += qualifies
        negative += qualifies and season_gap < 0
        balls += season_balls
        runs += season_runs
        expected += season_expected
        by_season.append({
            "season": season, "balls": season_balls, "matches": len(matches), "runs": season_runs,
            "expected_runs": float(season_expected), "raw_gap": float(season_gap),
            "qualifies": qualifies,
        })

    distinct_matches = len({row["match_id"] for matches in groups.values() for row in matches})
    raw = 100 * (runs - expected) / balls if balls else None
    # Algebraically equivalent to raw gap * balls / (balls + k).
    shrunk = 100 * (runs - expected) / (balls + SHRINKAGE_BALLS) if balls else None
    flag = shrunk <= WEAKNESS_THRESHOLD if shrunk is not None else None
    interval = _bootstrap(groups, benchmarks)
    label, reasons = _label(flag, balls, distinct_matches, len(groups), qualifying, negative, interval)
    if excluded_balls:
        reasons.append(f"{excluded_balls} balls excluded because the season benchmark was unavailable.")
    return {
        "label": label, "reasons": reasons, "balls": balls, "matches": distinct_matches,
        "seasons": len(groups), "qualifying_seasons": qualifying,
        "negative_qualifying_seasons": negative, "excluded_balls": excluded_balls,
        "actual_runs": runs if balls else None, "expected_runs": float(expected) if balls else None,
        "raw_gap": float(raw) if raw is not None else None,
        "raw_weakness_flag": raw <= WEAKNESS_THRESHOLD if raw is not None else None,
        "meets_minimum_sample": not _minimum_failures(balls, distinct_matches, len(groups)),
        "shrunk_gap": float(shrunk) if shrunk is not None else None,
        "weakness_flag": flag, "diagnostic_only": label == "Low" and flag is True,
        "interval": tuple(map(float, interval)) if interval is not None else None,
        "interval_reason": "No valid 90% raw-gap interval" if interval is None else None,
        "season_details": by_season,
    }


def _rate_slice(db, batter_id, phase, style, mode, first_season, last_season):
    if (phase not in {"powerplay", "middle", "death"} or style not in {"pace", "spin"}
            or not 2018 <= first_season <= last_season <= 2024):
        raise ValueError("Choose a valid phase, pace or spin, and seasons within 2018-2024")
    rows = db.execute(CONTRIBUTIONS.read_text(encoding="ascii"), {
        "batter_id": batter_id, "phase": phase, "style": style, "mode": mode,
        "first_season": first_season, "last_season": last_season,
    })
    result = rate_contributions(rows)
    return dict(result, batter_id=batter_id, phase=phase, style=style,
                mode=mode, first_season=first_season, last_season=last_season)


def rate_matchup(db, batter_id, phase, style, *, first_season=2018, last_season=2024):
    """Describe a development window using retrospective bowling styles."""
    return _rate_slice(db, batter_id, phase, style, "retrospective", first_season, last_season)


def rate_before_season(db, batter_id, phase, style, *, test_season, first_season=2018):
    """Use preseason styles and stop both target and league inputs before T."""
    if not 2019 <= test_season <= 2024:
        raise ValueError("Historical trust ratings require a development test season (2019-2024)")
    return _rate_slice(db, batter_id, phase, style, "preseason", first_season, test_season - 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batter_id")
    parser.add_argument("phase", choices=("powerplay", "middle", "death"))
    parser.add_argument("style", choices=("pace", "spin"))
    parser.add_argument("--database", default=ROOT / "data" / "development.sqlite")
    parser.add_argument("--first-season", type=int, default=2018)
    window = parser.add_mutually_exclusive_group()
    window.add_argument("--last-season", type=int)
    window.add_argument("--before-season", type=int)
    args = parser.parse_args()
    with closing(connect_metrics(args.database)) as db:
        common = (db, args.batter_id, args.phase, args.style)
        if args.before_season is not None:
            result = rate_before_season(*common, first_season=args.first_season,
                                        test_season=args.before_season)
        else:
            last_season = 2024 if args.last_season is None else args.last_season
            result = rate_matchup(*common, first_season=args.first_season, last_season=last_season)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
