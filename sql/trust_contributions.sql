WITH target AS (
    SELECT season, match_id, runs, balls
    FROM matchup_match
    WHERE mode = :mode AND phase = :phase AND style = :style
      AND batter_id = :batter_id AND season BETWEEN :first_season AND :last_season
),
benchmarks AS (
    SELECT season, runs, balls
    FROM matchup_league_season
    WHERE mode = :mode AND phase = :phase AND style = :style
      AND season BETWEEN :first_season AND :last_season
)
SELECT target.season, target.match_id, target.runs, target.balls,
       benchmarks.runs AS league_runs, benchmarks.balls AS league_balls
FROM target
LEFT JOIN benchmarks USING (season)
ORDER BY target.season, target.match_id;
