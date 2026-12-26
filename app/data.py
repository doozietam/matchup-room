"""Read-only workspace data; analytics stay in the existing SQL and Python engines."""

from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
from math import isfinite

from src.backtest import TEST_SEASONS, TRUST_LABELS, summarize_fold
from src.matchup_metrics import ROOT, connect_metrics, summarize
from src.trust_rating import rate_contributions


TEAM_ALIASES = {
    "Delhi Daredevils": "Delhi Capitals",
    "Kings XI Punjab": "Punjab Kings",
    "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
}
PHASES = {"powerplay": "Powerplay", "middle": "Middle", "death": "Death"}
STYLES = ("pace", "spin")
HEAD_TO_HEAD_SQL = ROOT / "sql" / "head_to_head.sql"
REPORT_FIELDS = {
    "test_season", "method", "trust_group", "candidate_count", "flags", "tested",
    "untestable", "persistent", "flag_coverage", "persistence_rate", "mean_future_gap",
    "untestable_reasons", "group_candidate_count", "diagnostic_only",
}
COUNT_FIELDS = ("candidate_count", "group_candidate_count", "tested", "untestable", "persistent")
UNTESTABLE_REASONS = {"missing_slice", "insufficient_test_balls", "missing_test_benchmark"}


def workspace_cache_identity(report_identity):
    summary_sql = (ROOT / "sql" / "matchup_summary.sql").read_bytes()
    return report_identity, sha256(summary_sql).hexdigest()


def load_setup(database):
    """Suggest actual batting appearances from each team's latest recorded season."""
    with closing(connect_metrics(database)) as db:
        appearances = db.execute("""
            SELECT i.batting_team AS team, d.season, d.batter_id, p.display_name,
                   COUNT(DISTINCT d.match_id) AS matches
            FROM matchup_development_deliveries AS d
            JOIN deliveries AS ball USING (delivery_id)
            JOIN innings AS i ON i.match_id = ball.match_id AND i.innings_number = ball.innings_number
            JOIN players AS p ON p.player_id = d.batter_id
            WHERE i.super_over = 0
            GROUP BY team, d.season, d.batter_id
        """).fetchall()
        cutoff = db.execute("""
            SELECT MAX(match_date) FROM matches
            WHERE match_date >= '2018-01-01' AND match_date < '2025-01-01'
        """).fetchone()[0]

    teams = defaultdict(lambda: defaultdict(dict))
    names = {}
    for row in appearances:
        team = TEAM_ALIASES.get(row["team"], row["team"])
        batter = row["batter_id"]
        names[batter] = row["display_name"]
        counts = teams[team][row["season"]]
        counts[batter] = counts.get(batter, 0) + row["matches"]

    suggestions = {}
    for team, seasons in sorted(teams.items()):
        latest = max(seasons)
        counts = seasons[latest]
        ordered = sorted(counts, key=lambda batter: (-counts[batter], names[batter], batter))
        suggestions[team] = {"season": latest, "batters": ordered[:5]}
    return cutoff, names, suggestions


def load_bowling_setup(database):
    """Use the fielding team in each recorded innings, not a player's current team."""
    with closing(connect_metrics(database)) as db:
        appearances = db.execute("""
            SELECT CASE i.batting_team
                       WHEN m.team_one THEN m.team_two
                       WHEN m.team_two THEN m.team_one
                   END AS team, d.season, d.bowler_id, p.display_name,
                   COUNT(DISTINCT d.match_id) AS matches
            FROM matchup_development_deliveries AS d
            JOIN deliveries AS ball USING (delivery_id)
            JOIN matches AS m ON m.match_id = ball.match_id
            JOIN innings AS i ON i.match_id = ball.match_id AND i.innings_number = ball.innings_number
            JOIN players AS p ON p.player_id = d.bowler_id
            WHERE i.super_over = 0
            GROUP BY team, d.season, d.bowler_id
        """).fetchall()

    # Pool appearances under the same canonical franchise name.
    teams = defaultdict(lambda: defaultdict(Counter))
    names = {}
    for row in appearances:
        if row["team"] is None:
            continue
        team = TEAM_ALIASES.get(row["team"], row["team"])
        bowler = row["bowler_id"]
        names[bowler] = row["display_name"]
        teams[team][row["season"]][bowler] += row["matches"]
    suggestions = {}
    for team, seasons in teams.items():
        latest = max(seasons)
        counts = seasons[latest]
        ordered = sorted(counts, key=lambda bowler: (-counts[bowler], names[bowler], bowler))
        suggestions[team] = {"season": latest, "bowlers": ordered[:5]}
    return names, suggestions


def head_to_head(database, batter_id, bowler_id, first, last):
    with closing(connect_metrics(database)) as db:
        rows = db.execute(HEAD_TO_HEAD_SQL.read_text(encoding="utf-8"), {
            "batter": batter_id, "bowler": bowler_id, "first": first, "last": last,
        })
        return {row["phase"]: dict(row) for row in rows}


def batter_matchups(database, batter_id, first_season, last_season):
    """Combine E009's summary with E010's ratings without reimplementing either."""
    with closing(connect_metrics(database)) as db:
        metrics = summarize(db, batter_id, first_season=first_season, last_season=last_season)
        matches = db.execute("""
            SELECT m.phase, m.style, m.season, m.match_id, m.runs, m.balls,
                   l.runs AS league_runs, l.balls AS league_balls
            FROM matchup_match AS m
            LEFT JOIN matchup_league_season AS l USING (mode, season, phase, style)
            WHERE m.mode = 'retrospective' AND m.batter_id = ?
              AND m.season BETWEEN ? AND ?
        """, (batter_id, first_season, last_season)).fetchall()
    groups = defaultdict(list)
    for row in matches:
        groups[row["phase"], row["style"]].append(row)
    return [
        {**dict(row), "trust": rate_contributions(groups[row["phase"], row["style"]])}
        for row in metrics
    ]


def load_coverage(database):
    with closing(connect_metrics(database)) as db:
        return [dict(row) for row in db.execute("""
            SELECT mode, season, eligible_deliveries, unknown_deliveries FROM matchup_coverage
            UNION ALL
            SELECT mode, NULL, SUM(eligible_deliveries), SUM(unknown_deliveries)
            FROM matchup_coverage GROUP BY mode
            ORDER BY season, mode
        """)]


def read_backtest(path, identity):
    report = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(report, dict) or report.get("provenance") != identity:
        raise ValueError("The report is stale or lacks provenance for this data and method.")
    rows = report.get("summary")
    if not isinstance(rows, list) or any(not isinstance(row, dict) or REPORT_FIELDS - row.keys() for row in rows):
        raise ValueError("The report is incomplete or has an unexpected format.")
    expected_keys = {(season, row["method"], row["trust_group"])
                     for season in (None, *TEST_SEASONS) for row in summarize_fold([], season)}
    indexed = {}
    for row in rows:
        season, method, group = row["test_season"], row["method"], row["trust_group"]
        if ((season is not None and type(season) is not int)
                or not isinstance(method, str) or not isinstance(group, str)):
            raise ValueError("The report has an invalid season, method or trust group.")
        key = season, method, group
        if key not in expected_keys or key in indexed:
            raise ValueError("The report has an unexpected or duplicate summary row.")
        validate_report_row(row)
        indexed[key] = row
    if indexed.keys() != expected_keys:
        raise ValueError("The report is incomplete or has an unexpected format.")
    validate_report_totals(indexed)
    return rows


def nonnegative_integer(value):
    return type(value) is int and value >= 0


def finite_number(value):
    return type(value) is int or (type(value) is float and isfinite(value))


def validate_report_row(row):
    if any(not nonnegative_integer(row[field]) for field in COUNT_FIELDS):
        raise ValueError("The report contains an invalid count.")
    candidates, group_count, tested, untestable, persistent = (row[field] for field in COUNT_FIELDS)
    base_rate = row["method"] == "base_rate"
    flags = row["flags"]
    if (persistent > tested or group_count > candidates
            or (row["trust_group"] == "All" and group_count != candidates)
            or (base_rate and flags is not None)
            or (not base_rate and (not nonnegative_integer(flags) or flags > group_count))
            or tested + untestable != (group_count if base_rate else flags)):
        raise ValueError("The report counts do not agree with their denominators.")
    for field, numerator, denominator in (("flag_coverage", flags, candidates),
                                          ("persistence_rate", persistent, tested)):
        value = row[field]
        expected = numerator / denominator if numerator is not None and denominator else None
        if value != expected or (value is not None and not finite_number(value)):
            raise ValueError(f"The report {field} does not agree with its denominator.")
    mean_gap = row["mean_future_gap"]
    if (tested and not finite_number(mean_gap)) or (not tested and mean_gap is not None):
        raise ValueError("The report mean future gap does not agree with the tested count.")
    reasons = row["untestable_reasons"]
    if (not isinstance(reasons, dict) or reasons.keys() - UNTESTABLE_REASONS
            or any(not nonnegative_integer(count) for count in reasons.values())
            or sum(reasons.values()) != untestable):
        raise ValueError("The report untestable reasons do not agree with the untestable count.")
    if row["diagnostic_only"] is not (row["method"] == "shrunk_gap" and row["trust_group"] == "Low"):
        raise ValueError("The report contains an invalid diagnostic flag.")


def validate_report_totals(indexed):
    for (season, method, group), row in indexed.items():
        if row["candidate_count"] != indexed[season, "base_rate", "All"]["candidate_count"]:
            raise ValueError("The report methods do not share a common candidate count.")
        if season is not None:
            continue
        folds = [indexed[test_season, method, group] for test_season in TEST_SEASONS]
        fields = COUNT_FIELDS if method == "base_rate" else (*COUNT_FIELDS, "flags")
        if any(row[field] != sum(fold[field] for fold in folds) for field in fields):
            raise ValueError("The overall report counts do not agree with the seasonal folds.")
    for season in (None, *TEST_SEASONS):
        for method in ("base_rate", "raw_gap", "sample_size_only", "shrunk_gap"):
            is_shrunk = method == "shrunk_gap"
            group = "High+Medium" if is_shrunk else "All"
            components = ("High", "Medium") if is_shrunk else TRUST_LABELS
            total = indexed[season, method, group]
            fields = COUNT_FIELDS[1:] if method == "base_rate" else (*COUNT_FIELDS[1:], "flags")
            if any(total[field] != sum(indexed[season, method, label][field] for label in components)
                   for field in fields):
                raise ValueError("The report totals do not agree with their trust breakdowns.")
