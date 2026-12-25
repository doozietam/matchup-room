# Owner scorecard checks — completed

The target in [SPEC.md](../SPEC.md) is at least five published scorecards from different development seasons. The owner independently reconciled both innings and the revised chase target in the 2023 final (`1370353`) during E007. On 26 December 2026 (IST), the owner confirmed completing the four 2018–2021 comparisons below, meeting the five-season target. The owner-reported totals are in [E013](EVIDENCE_LOG.md#e013--review-reproducibility-corrections-and-proposed-methodology-freeze); the exercise remains answer-free. The partial 2024 checks were not counted.

| Season | Cricsheet match ID | Published scorecard | Independent check |
| --- | --- | --- | --- |
| 2018 | `1136620` | [CSK–SRH final](https://www.cricbuzz.com/live-cricket-scorecard/20120/indian-premier-league-2018-final) | First innings, SRH: total, extras and legal balls. For the CSK chase, explain why an ordinary early finish is not an officially shortened innings. |
| 2019 | `1181768` | [MI–CSK final](https://www.cricbuzz.com/live-cricket-scorecard/22509/indian-premier-league-2019-final) | First innings, MI: total, extras and legal balls. Find the wide records and check their runs against the extras line. |
| 2020 | `1237181` | [MI–DC final](https://www.cricbuzz.com/live-cricket-scorecard/31622/indian-premier-league-2020-final) | First innings, DC: total, extras and legal balls. Confirm the match date belongs to 2020 even though the source season label is `2020/21`. |
| 2021 | `1254117` | [CSK–KKR final](https://m.cricbuzz.com/live-cricket-scorecard/37676/csk-vs-kkr-final-indian-premier-league-2021) | First innings, CSK: total, extras and legal balls. Check the no-ball count in the extras and explain why the batting and legal-ball denominators differ. |

## Run the exercise

1. Open the existing development database read-only. From the repository root, run `.\.venv\Scripts\python.exe -B`, then enter:

   ```python
   import sqlite3
   from pathlib import Path
   uri = Path("data/development.sqlite").resolve().as_uri() + "?mode=ro"
   db = sqlite3.connect(uri, uri=True)
   ```

2. Use the scaffold below with `db.execute(query, ("MATCH_ID", 1)).fetchall()`. Put the SQL in a triple-quoted Python string assigned to `query`. Replace the ID for each case; use innings `2` for the 2018 chase. Complete the totals and add a legal-ball count: credit one only when `extras_json` has neither `wides` nor `noballs`. Use `json_extract` or `json_type` to inspect those fields. Check standalone innings penalties separately if the scorecard and delivery sum disagree; don't add them twice.

   ```sql
   SELECT m.match_date, m.season, i.batting_team, d.innings_number,
          COUNT(*) AS delivery_records,
          SUM(/* fill in team total column */) AS team_runs,
          SUM(/* fill in extras column */) AS extras,
          SUM(/* fill in legal-ball condition */) AS legal_balls
   FROM deliveries AS d
   JOIN matches AS m USING (match_id)
   JOIN innings AS i USING (match_id, innings_number)
   WHERE d.match_id = ? AND d.innings_number = ?
   GROUP BY m.match_date, m.season, i.batting_team, d.innings_number;
   ```

3. Compare your output with the scorecard's innings total, extras and overs. Convert `X.Y` overs to `6 × X + Y` legal balls; `X.Y` isn't a decimal. If a wicket or quota looks unusual, inspect the raw wicket records or `target_json` rather than inferring it from the delivery count alone. Record your match ID, SQL totals, scorecard totals and any discrepancy. Mark a check complete only after comparing it yourself.
