"""Read-only workspace data; analytics stay in the existing SQL and Python engines."""

from collections import defaultdict
from contextlib import closing
import json

from src.backtest import TEST_SEASONS, summarize_fold
from src.matchup_metrics import connect_metrics, summarize
from src.trust_rating import rate_contributions


TEAM_ALIASES = {
    "Delhi Daredevils": "Delhi Capitals",
    "Kings XI Punjab": "Punjab Kings",
    "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
}
PHASES = {"powerplay": "Powerplay", "middle": "Middle", "death": "Death"}
STYLES = ("pace", "spin")
REPORT_FIELDS = {
    "test_season", "method", "trust_group", "candidate_count", "flags", "tested",
    "untestable", "persistent", "flag_coverage", "persistence_rate", "mean_future_gap",
    "untestable_reasons",
}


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
    actual_keys = {(row["test_season"], row["method"], row["trust_group"]) for row in rows}
    if len(rows) != len(expected_keys) or actual_keys != expected_keys:
        raise ValueError("The report is incomplete or has an unexpected format.")
    return rows
