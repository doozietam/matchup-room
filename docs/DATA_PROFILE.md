# IPL development data profile (E007)

## Source and rebuild

Ball-by-ball data and player identifiers are from [Cricsheet](https://cricsheet.org/), under the [Open Data Commons Attribution License 1.0](https://opendatacommons.org/licenses/by/1-0/). See [Cricsheet licensing](https://cricsheet.org/licensing/). Keep Cricsheet credit and the applicable licence notices with any public use of the data or derived outputs.

From the repository root in PowerShell, using the project Python environment:

```powershell
.\.venv\Scripts\python.exe -B -m src.ingest_development
```

The command downloads only the seven **By Year → Men → JSON** archives from [Cricsheet downloads](https://cricsheet.org/downloads/) if they are not already cached. It reads each archive's index, extracts only its IPL entries under `data/raw/development/`, and writes `data/development.sqlite`. The single-match database is not used. For a 2018-only trial, add `--through 2018`; this limits the command's work but does not remove years already in a database. Network access is needed only for missing archives. Neither 2025 nor 2026 is downloaded or read.

The Git-ignored per-file report is `data/raw/development/report-through-2024.json`. It records the archive URL, checksum and local archive write time in UTC, plus each selected match ID and disposition. Keep the cached ZIPs to reproduce this exact snapshot: upstream revisions may change the contents of future downloads. An identical file is skipped on rerun; a changed file for an existing match ID is reported, not overwritten. A source-marked no-result file with no deliveries is an intentional exclusion; other invalid inputs are reported as failures, and a failed match leaves no partially inserted rows.

E013 verifies every requested archive against the hashes below before importing matches. A mismatched cache is left untouched; a mismatched download is not saved. Restore the matching audited archive through an authorised source before retrying. No replacement snapshot is adopted automatically.

## Source snapshots and coverage

Downloaded **2026-12-19 UTC**. Each year links to its exact source URL; the hashes identify the downloaded ZIPs.

| Archive | IPL files selected and imported | ZIP SHA-256 |
| --- | ---: | --- |
| [2018](https://cricsheet.org/downloads/2018_male_json.zip) | 60 | `b27bf64f613a6e39385bcb823323667737209864aa368cd5750f36f429980e74` |
| [2019](https://cricsheet.org/downloads/2019_male_json.zip) | 60 | `4ecf77a21d1fa36b37c13011ac2b5c3a1cf4731aa9bc4a53af14d048fd8436ba` |
| [2020](https://cricsheet.org/downloads/2020_male_json.zip) | 60 | `42ccbacb788bb82466cfbaa883d116f62440b145d5c8f2020db1b2cb4f59ed01` |
| [2021](https://cricsheet.org/downloads/2021_male_json.zip) | 60 | `84b5d7c9d6212b2af5f4b8861710ae826b69c89c3756d0a0612f34f3ea81b841` |
| [2022](https://cricsheet.org/downloads/2022_male_json.zip) | 74 | `1a3b94fc32d6ea4e13811b0846283e551699db6bbac550d4fe130be46c5ce2cb` |
| [2023](https://cricsheet.org/downloads/2023_male_json.zip) | 74 | `cf6c36f77af7ad687c4d452cd62c8c37597c45752a12055c9a66c4ef263044ad` |
| [2024](https://cricsheet.org/downloads/2024_male_json.zip) | 71 | `f3b8129074c629fd83388dca1e56a6020fdcc998e9ad074ecbc0dc4875310414` |
| **Total** | **459** | |

2018 was imported first (60); the full command added 399 matches. The rerun marked all **459 unchanged**, with **zero ingestion failures** and **zero selected no-play exclusions**. 2024 fixtures [63](https://www.iplt20.com/news/article/tata-ipl-2024-match-63-gt-vs-kkr-match-report), [66](https://www.iplt20.com/news/article/tata-ipl-2024-match-66-srh-vs-gt-match-report) and [70](https://www.iplt20.com/news/article/tata-ipl-2024-match-70-rr-vs-kkr-match-report) were abandoned without a ball and had no indexed file; these are coverage gaps, not ingestion failures. Counts describe the archive snapshot, not independent verification of every scheduled fixture.

## Validation and scorecard reconciliation

- SQLite held **459 matches, 398 player IDs, 933 innings, 110,460 delivery records and 5,512 wicket records**. The database passed `integrity_check` and `foreign_key_check`; delivery IDs were unique and dates stayed in 2018–2024. All 933 innings agreed with the JSON on delivery counts, bat runs, extras, totals, legal-ball counts and wicket-event counts. A legal ball excludes wides and no-balls; a delivery record includes them.
- All selected files used JSON format **1.3.0**. The source's season label `2020/21` was preserved for the 2020 IPL archive. Team names remain as supplied (e.g., Bangalore/Bengaluru); canonical team aliases are deferred. People are joined by Cricsheet ID, not display name.
- Retained for reconciliation: **16 super-over innings**, **5 D/L matches**, **7 regular innings with a recorded target below 20 overs**, **2 played no-results** (IDs `1178424`, `1359519`), and **1 source-marked miscounted over**. No standalone innings penalty runs were recorded in this snapshot. These categories can overlap. The target field is not proof that every other innings had a full quota. Analytical exclusions and official innings limits still need validation; no matchup measures were built.
- Codex checked the innings below against published scorecards. The owner independently reconciled both innings and the revised target of the 2023 final (E007). The E006 check covered only a 2024 first over, and E009 covered a 2024 delivery-view-to-aggregate check; neither establishes an owner scorecard reconciliation for 2024. See the [four remaining owner exercises](OWNER_SCORECARD_CHECKS.md).

| Match and scorecard | Innings checked | SQLite and scorecard | Extras |
| --- | --- | --- | ---: |
| [2018 final](https://www.cricbuzz.com/live-cricket-scorecard/20120/indian-premier-league-2018-final), `1136620` | Sunrisers Hyderabad | 178/6 (20.0) | 8 |
| [2019 final](https://www.cricbuzz.com/live-cricket-scorecard/22509/mi-vs-csk-final-indian-premier-league-2019), `1181768` | Mumbai Indians | 149/8 (20.0) | 3 |
| [2020 final](https://www.cricbuzz.com/live-cricket-scorecard/31622/indian-premier-league-2020-final), `1237181` | Delhi Capitals | 156/7 (20.0) | 4 |
| [2021 final](https://m.cricbuzz.com/live-cricket-scorecard/37676/csk-vs-kkr-final-indian-premier-league-2021), `1254117` | Chennai Super Kings | 192/3 (20.0) | 6 |
| [2023 final](https://www.cricbuzz.com/live-cricket-scorecard/72622/csk-vs-gt-final-reserve-day-indian-premier-league-2023), `1370353` | Chennai Super Kings, reduced chase | 171/5 (15.0) | 5 |
| [2024 opener](https://www.cricbuzz.com/live-cricket-scorecard/89654/csk-vs-rcb-1st-match-indian-premier-league-2024), `1422119` | Royal Challengers Bengaluru | 173/6 (20.0) | 13 |
