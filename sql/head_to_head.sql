SELECT phase, COUNT(*) AS records,
       SUM(batter_runs) AS runs, SUM(balls_faced) AS balls,
       100.0 * SUM(batter_runs) / NULLIF(SUM(balls_faced), 0) AS strike_rate,
       SUM(dismissals) AS dismissals,
       100.0 * SUM(dots) / NULLIF(SUM(balls_faced), 0) AS dot_pct,
       100.0 * SUM(boundaries) / NULLIF(SUM(balls_faced), 0) AS boundary_pct,
       COUNT(DISTINCT CASE WHEN balls_faced THEN match_id END) AS matches,
       COUNT(DISTINCT CASE WHEN balls_faced THEN season END) AS seasons
FROM matchup_deliveries
WHERE mode = 'retrospective' AND batter_id = :batter AND bowler_id = :bowler
  AND season BETWEEN :first AND :last
GROUP BY phase;
