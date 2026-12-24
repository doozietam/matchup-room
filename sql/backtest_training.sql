WITH training_matches AS (
    SELECT season, match_id, batter_id, phase, style, runs, balls
    FROM matchup_match
    WHERE mode = 'preseason' AND season >= 2018 AND season < :test_season
      AND balls > 0 AND style IN ('pace', 'spin')
),
training_benchmarks AS (
    SELECT season, phase, style, runs, balls
    FROM matchup_league_season
    WHERE mode = 'preseason' AND season >= 2018 AND season < :test_season
      AND balls > 0 AND runs IS NOT NULL
)
SELECT m.*, l.runs AS league_runs, l.balls AS league_balls
FROM training_matches AS m
JOIN training_benchmarks AS l USING (season, phase, style)
ORDER BY m.batter_id, m.phase, m.style, m.season, m.match_id;
