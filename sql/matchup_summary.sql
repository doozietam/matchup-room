WITH target AS (
    SELECT s.*, l.runs_per_ball, s.balls * l.runs_per_ball AS expected_runs
    FROM matchup_season AS s
    JOIN matchup_league_season AS l USING (mode, season, phase, style)
    WHERE s.mode = :mode AND s.batter_id = :batter_id
      AND s.season BETWEEN :first_season AND :last_season
),
personal AS (
    SELECT t.phase, t.style, SUM(other.runs) AS personal_runs,
           SUM(other.balls) AS personal_balls, COUNT(*) AS personal_seasons
    FROM target AS t
    JOIN matchup_season AS other USING (mode, season, batter_id, phase)
    WHERE t.style <> other.style AND t.balls > 0 AND other.balls > 0
    GROUP BY t.phase, t.style
),
totals AS (
    SELECT phase, style, SUM(delivery_records) AS delivery_records, SUM(runs) AS runs,
           SUM(balls) AS balls, SUM(dots) AS dots, SUM(boundaries) AS boundaries,
           SUM(dismissals) AS dismissals, SUM(matches) AS matches,
           COUNT(*) FILTER (WHERE balls > 0) AS seasons,
           SUM(expected_runs) AS expected_runs,
           SUM(balls) FILTER (WHERE runs_per_ball IS NOT NULL) AS benchmark_balls,
           SUM(runs) FILTER (WHERE runs_per_ball IS NOT NULL) AS benchmark_actual_runs
    FROM target
    GROUP BY phase, style
)
SELECT totals.*, 100.0 * runs / NULLIF(balls, 0) AS strike_rate,
       100.0 * dots / NULLIF(balls, 0) AS batter_dot_pct,
       100.0 * boundaries / NULLIF(balls, 0) AS boundary_pct,
       100.0 * expected_runs / NULLIF(benchmark_balls, 0) AS benchmark_strike_rate,
       100.0 * (benchmark_actual_runs - expected_runs) / NULLIF(benchmark_balls, 0) AS raw_gap,
       balls - COALESCE(benchmark_balls, 0) AS balls_without_benchmark,
       personal_runs, personal_balls, personal_seasons,
       100.0 * personal_runs / NULLIF(personal_balls, 0) AS personal_strike_rate
FROM totals
LEFT JOIN personal USING (phase, style)
ORDER BY CASE phase WHEN 'powerplay' THEN 1 WHEN 'middle' THEN 2 ELSE 3 END, style;
