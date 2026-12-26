# matchup-room
An evidence-driven IPL opposition analysis tool that evaluates batter vs bowling-type matchups, assigns trust ratings, and tests whether historical insights persist in later seasons. Being developed for the GeeksforGeeks × OpenAI Build with Codex challenge.

## Build the public development database

For the runnable release, follow [Release and deployment](docs/RELEASE.md) instead of rebuilding. A fresh app checkout can use a verified local ZIP or the pinned GitHub Release asset once it is published. The initial public release and cloud deployment are pending approval.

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

In **Match Setup**, choose a team and edit its historical batter shortlist. **Batter Analysis** has the full six-slice grid and drill-down; **Match Plan** exports up to one review candidate per selected batter as an offline HTML file. Open it in a browser and print on A4 or save to PDF. **Backtest Results** compares the methods and trust groups, and **Method & Data** shows eligibility, source credit and Unknown coverage. No lineup is represented as current. In the [verified development backtest](docs/DEVELOPMENT_BACKTEST.md), High-trust flags persisted in 31/49 tested cases (63.27%), versus 54/80 (67.50%) for Medium. These are candidates for review, not proven tactics. Hold-out evaluation is pending.

## Continuous integration

The [CI workflow](.github/workflows/ci.yml) checks dependencies and runs the full pytest suite on GitHub-hosted Ubuntu with Python 3.14. It runs on pushes to `main`, pull requests and manual dispatch. Tests use synthetic fixtures and the committed public seed; no dataset build, local SQLite database, private materials, hold-out data or repository secrets are needed.

Run the same checks locally:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt pytest==9.2.0
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider tests
```

After pushing, open **Actions → CI** and select the run for your commit (or check the PR’s **Checks** tab). Open **Dependency check and pytest** to see the dependency and test output. Once CI is on the default branch, use **Run workflow → main → Run workflow** for a manual check.
