-- Keep one row per recorded delivery before expanding the two mapping modes.
CREATE TEMP VIEW matchup_development_deliveries AS
SELECT d.delivery_id, d.match_id, d.batter_id, d.bowler_id, d.over_number,
       CAST(substr(m.match_date, 1, 4) AS INTEGER) AS season,
       CASE
         WHEN json_extract(m.outcome_json, '$.result') IN ('no result', 'abandoned') THEN 'no result'
         WHEN i.super_over = 1 THEN 'super over'
         WHEN m.scheduled_overs < 20 OR json_extract(i.target_json, '$.overs') < 20
           OR (i.innings_number = 1 AND i.match_id IN ('1136566','1136592','1426298'))
           THEN 'shortened innings'
         WHEN d.over_number >= 20 THEN 'outside standard phase'
       END AS exclusion,
       CASE
         WHEN d.over_number < 6 THEN 'powerplay'
         WHEN d.over_number < 15 THEN 'middle'
         WHEN d.over_number < 20 THEN 'death'
       END AS phase,
       d.batter_runs,
       json_type(d.extras_json, '$.wides') IS NULL AS balls_faced,
       d.non_boundary
FROM deliveries AS d
JOIN matches AS m USING (match_id)
JOIN innings AS i USING (match_id, innings_number)
WHERE m.match_date >= '2018-01-01' AND m.match_date < '2025-01-01';

CREATE TEMP VIEW matchup_deliveries AS
WITH modes(mode) AS (VALUES ('retrospective'), ('preseason')),
cutoffs AS (
    SELECT CAST(substr(match_date, 1, 4) AS INTEGER) AS season, MIN(match_date) AS cutoff
    FROM matches
    WHERE match_date >= '2018-01-01' AND match_date < '2025-01-01'
    GROUP BY season
)
SELECT mode, d.*,
       COALESCE(CASE mode WHEN 'retrospective' THEN r.style ELSE p.style END, 'unknown') AS style,
       (d.balls_faced AND d.batter_runs = 0) AS dots,
       (d.balls_faced AND d.batter_runs IN (4, 6) AND d.non_boundary = 0) AS boundaries,
       EXISTS (
           SELECT 1 FROM wickets AS w
           WHERE w.delivery_id = d.delivery_id AND w.player_out_id = d.batter_id
             AND w.kind IN ('bowled', 'caught', 'caught and bowled', 'lbw', 'stumped', 'hit wicket')
       ) AS dismissals
FROM matchup_development_deliveries AS d
JOIN cutoffs USING (season)
CROSS JOIN modes
LEFT JOIN matchup_public_styles AS r
  ON r.player_id = d.bowler_id AND r.season = 0 AND mode = 'retrospective'
LEFT JOIN matchup_public_styles AS p
  ON p.player_id = d.bowler_id AND p.season = d.season AND mode = 'preseason'
 AND p.source_date < cutoffs.cutoff
WHERE d.exclusion IS NULL;

CREATE TEMP VIEW matchup_match AS
SELECT mode, season, match_id, batter_id, phase, style, COUNT(*) AS delivery_records,
       SUM(batter_runs) AS runs, SUM(balls_faced) AS balls, SUM(dots) AS dots,
       SUM(boundaries) AS boundaries, SUM(dismissals) AS dismissals
FROM matchup_deliveries
WHERE style IN ('pace', 'spin')
GROUP BY mode, season, match_id, batter_id, phase, style;

CREATE TEMP VIEW matchup_season AS
SELECT mode, season, batter_id, phase, style, SUM(delivery_records) AS delivery_records,
       SUM(runs) AS runs, SUM(balls) AS balls, SUM(dots) AS dots,
       SUM(boundaries) AS boundaries, SUM(dismissals) AS dismissals,
       COUNT(*) FILTER (WHERE balls > 0) AS matches
FROM matchup_match
GROUP BY mode, season, batter_id, phase, style;

CREATE TEMP VIEW matchup_league_season AS
SELECT mode, season, phase, style, SUM(runs) AS runs, SUM(balls) AS balls,
       1.0 * SUM(runs) / NULLIF(SUM(balls), 0) AS runs_per_ball
FROM matchup_season
GROUP BY mode, season, phase, style;

CREATE TEMP VIEW matchup_coverage AS
SELECT mode, season, COUNT(*) AS eligible_deliveries,
       COUNT(*) FILTER (WHERE style = 'unknown') AS unknown_deliveries,
       SUM(balls_faced) AS eligible_balls,
       SUM(balls_faced AND style = 'unknown') AS unknown_balls
FROM matchup_deliveries
GROUP BY mode, season;

