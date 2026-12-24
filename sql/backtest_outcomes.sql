WITH test_slices AS (
    SELECT batter_id, phase, style, runs, balls
    FROM matchup_season
    WHERE mode = 'preseason' AND season = :test_season AND style IN ('pace', 'spin')
),
test_benchmarks AS (
    SELECT phase, style, runs, balls
    FROM matchup_league_season
    WHERE mode = 'preseason' AND season = :test_season
)
SELECT s.*, l.runs AS league_runs, l.balls AS league_balls
FROM test_slices AS s
LEFT JOIN test_benchmarks AS l USING (phase, style);
