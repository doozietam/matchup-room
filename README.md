# matchup-room
An evidence-driven IPL opposition analysis tool that evaluates batter vs bowling-type matchups, assigns trust ratings, and tests whether historical insights persist in later seasons. Being developed for the GeeksforGeeks × OpenAI Build with Codex challenge.

## Build the public development database

For the runnable release, follow [Release and deployment](docs/RELEASE.md) instead of rebuilding. A fresh app checkout can use a verified local ZIP or the pinned [public v1.0.0 GitHub Release asset](https://github.com/doozietam/matchup-room/releases/tag/v1.0.0). The owner verified the runnable release; hosted verification remains pending.

From the repository root, use Python 3.11 or newer:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -B -m src.ingest_development
.\.venv\Scripts\python.exe -B -m src.map_bowling_styles --mapping data/seeds/bowling_styles.v1.json
```

On macOS or Linux, use `python3` to create the environment and `.venv/bin/python` for the two build commands. The build uses the standard library. Ingestion downloads only the 2018–2024 Cricsheet year archives when missing. The mapping step is offline and does not require private audit files.

See [public seed coverage and attribution](docs/BOWLING_STYLE_MAPPING.md) for the expected counts, checksum, and handling of Unknown. The [data profile](docs/DATA_PROFILE.md) lists the archive URLs and audited checksums. The counts in the docs refer to those audited inputs.

The build accepts only the seven audited archive hashes. If an upstream download or cached ZIP differs, ingestion stops before importing matches and reports the expected and observed hashes. Use the authorised matching snapshot; do not update the expected hashes to make the build pass.

## Run the Streamlit workspace locally

After building the database, run from the repository root (verified with Python 3.14.11):

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B -m src.backtest --output
.\.venv\Scripts\python.exe -m streamlit run app/workspace.py
```

On macOS or Linux, use `.venv/bin/python` in place of the Windows launcher. Report generation runs all four development folds and can take several minutes. The app's other views work without the report. If Backtest Results says the report is missing or stale, repeat the `--output` command and reload the page. It uses the public database and committed public seed v1 only; no private mapping or hold-out inputs are needed. The first analysis for a new shortlist can take about a minute or more. The app caches each batter and season window for later views; select just one batter for a quick first check.

Start on **Home** for verified development counts and a backtest snapshot. **Metrics Explained** provides worked examples and an illustrative shrinkage calculator. In **Match Setup**, choose a team and edit its historical batter shortlist. **Batter Analysis** has the full six-slice grid and drill-down; **Match Plan** exports up to one review candidate per selected batter as an offline HTML file. Open it in a browser and print on A4 or save to PDF. **Backtest Results** compares the methods and trust groups, and **Method & Data** shows eligibility, source credit and Unknown coverage. No lineup is represented as current. In the [verified development backtest](docs/DEVELOPMENT_BACKTEST.md), High-trust flags persisted in 31/49 tested cases (63.27%), versus 54/80 (67.50%) for Medium. These are candidates for review, not proven tactics. Hold-out evaluation is pending.

### Head-to-Head in the first public release

In **Match Setup**, choose the opposition batting team and a different **Own bowling team**. Edit both historical shortlists, then choose one batter and one bowler in **Head-to-Head**. The teams suggest players, not filters: the lookup follows player IDs across eligible IPL encounters in the chosen 2018–2024 season range, including previous teams. Unknown-style bowlers are included. Match and season counts require positive balls faced; a wide stumping can record a dismissal without a ball faced. Rates are unavailable in such a sample, which is different from no eligible encounter.

In this workspace revision, save one or more phases from multiple pairs to **Match Plan** during your session. Browsing other players preserves them. Removing a shortlisted player drops only affected rows; changing the analysis period drops rows saved for the old period. Remove individual phases, whole pairs or confirm clearing everything. Short briefs (up to five batters) include up to two direct rows; larger briefs reserve space for the bowling-type evidence. Omission counts are explicit. These are descriptive encounters, never trust ratings or bowling recommendations. The original single-pair lookup in v1.0.0 was merged in [PR #1](https://github.com/doozietam/matchup-room/pull/1). It uses the unchanged verified development bundle and does not modify the [frozen V1 statistical methodology](docs/METHODOLOGY_FREEZE_V1.md) or development backtest.

**Independent SQL exercise:** Use the verified development database. For Dhoni against Bumrah in the powerplay of match `1216521`, join the two player IDs to `players` if you want to confirm the names. First inspect the individual deliveries. Then aggregate runs and balls faced and count matches and seasons with positive balls. In the raw records, powerplay uses indices 0–5 and wides do not count as balls faced:

```sql
SELECT d.match_id, d.over_number, d.delivery_position, d.batter_runs,
       json_type(d.extras_json, '$.wides') IS NULL AS ball_faced
FROM deliveries AS d
JOIN innings AS i USING (match_id, innings_number)
WHERE d.match_id = '1216521'
  AND d.batter_id = '4a8a2e3b' AND d.bowler_id = '462411b3'
  AND i.super_over = 0 AND d.over_number BETWEEN 0 AND 5
ORDER BY d.innings_number, d.over_number, d.delivery_position;
```

This exercise targets a known eligible match. Use **2020–2020** in the app and compare the Powerplay row; the app also applies the full frozen eligibility rules.

## Continuous integration

The [CI workflow](.github/workflows/ci.yml) checks dependencies and runs the full pytest suite on GitHub-hosted Ubuntu with Python 3.14. It runs on pushes to `main`, pull requests and manual dispatch. Tests use synthetic fixtures and the committed public seed; no dataset build, local SQLite database, private materials, hold-out data or repository secrets are needed.

Run the same checks locally:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt pytest==9.2.0
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider tests
```

After pushing, open **Actions → CI** and select the run for your commit (or check the PR’s **Checks** tab). Open **Dependency check and pytest** to see the dependency and test output. Once CI is on the default branch, use **Run workflow → main → Run workflow** for a manual check.
