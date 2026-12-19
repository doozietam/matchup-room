# Codex Evidence Log

## E006 — Single-match ingestion and verification

| Field | Record |
| --- | --- |
| Evidence ID and date | E006 · 2026-12-18 |
| Lifecycle stage | Build and Test |
| Task and capability | Codex explained the table design, edited Python, SQL and test files, and used PowerShell, Git, the existing Python installation, SQLite, pip and pytest to set up and verify the single-match import. |
| Timestamps | Implementation preflight check: 2026-12-18 18:35:09 IST; final automated verification: 2026-12-18 19:31:10 IST. These are observed tool timestamps, not the exact chat boundaries. |
| Model, reasoning effort and token usage | Unknown; model and effort not confirmed by the owner and token usage not available here. |
| Selection reason | The owner directed Codex to reuse the existing Python 3.14.11 installation and approved an isolated `.venv` with pytest. Model and effort selection reason not confirmed. |
| Original prompt | Main chat: “I now approve E006: building a minimal data ingestion script for this single IPL match.” Environment follow-up in the terminal-command side chat: “Use the existing Python 3.14.11 installation.” |
| Result and files affected | Environment follow-up created the ignored `.venv` and this note. Installed pytest 9.2.0 and its required dependencies only in `.venv`. Implementation added [schema.sql](../sql/schema.sql), [ingest_match.py](../src/ingest_match.py) and [test_ingest_match.py](../tests/test_ingest_match.py), and extended this entry. Only match 1422119 was imported, into a temporary SQLite database outside the repository. No global install, portable Python download or hold-out data access. |
| Verification | `git check-ignore -v -- .venv/ .venv/Scripts/python.exe` matched `.gitignore:6` before creation. `python -B -m venv .venv` completed. The virtual environment reported Python 3.14.11. Installed `pytest` from PyPI with `pip --require-virtualenv`; `pip check` reported `No broken requirements found.` `.venv` was not staged or tracked. |
| Test runs | Before the suite existed, `.\.venv\Scripts\python.exe -B -m pytest -q tests` returned exit 4: `ERROR: file or directory not found: tests`. After implementation, the same command returned exit 0: **4 passed in 0.23s**. |
| Real-match check | The ingestion CLI imported 249 delivery records. SQLite queries confirmed RCB's 129 records, 160 bat runs, 13 extras, 173 total, 120 legal balls and 6 wickets. The two opening `0.1` labels had distinct IDs; `PRAGMA foreign_key_check` returned no violations. |
| My verification | Owner confirmed the source file exists and is Git-ignored. In the 2026-12-19 follow-up, the owner reported independently running the ingestion suite (**4 passed in 0.18s**) and importing match 1422119 into SQLite (**249 delivery records**). The owner wrote an initial SQL query and corrected a column name and the aggregation with help from ChatGPT outside Codex. The corrected query filtered to innings 1, over 0 and returned **7 delivery records, 6 batter runs, 1 extra and 7 total runs**. |
| Problems and corrections | The sandbox could not resolve `python` or `py` and denied access to the user-local base Python. The `.venv` launcher also failed inside the sandbox (exit 103, `Access is denied`). Portable Python was attempted but not downloaded; the escalated request was rejected. Used the existing interpreter instead, with approved escalation for environment setup and final verification. |
| Session proof | Pending owner-supplied screenshot or approved session record. |
| Commit | Pending; no commit or push performed. |
| Status | Implementation, Codex verification and owner verification complete; commit and session proof pending. |

## E007 — Development-only IPL ingestion

| Field | Record |
| --- | --- |
| Evidence ID and date | E007 · 2026-12-19 |
| Lifecycle stage | Plan, Build, Test and Document |
| Task and capability | Codex used repository inspection, Git, PowerShell, Python, SQLite, pytest and published scorecards to plan, implement, verify and document the IPL 2018–2024 development build. |
| Timestamps | Observed IST: plan review 23:13:13, build preflight 23:18:14, final automated database verification 23:29:32 on 2026-12-19. These are tool timestamps, not exact chat boundaries. |
| Model, reasoning effort and token usage | Unavailable here; owner confirmation pending. |
| Selection reason | Owner approved a 2018 pilot followed by the remaining development years, reusing the tested importer. Model and effort selection reason not confirmed. |
| Original prompt | This chat: “For E007, propose a minimal plan…” and “I have reviewed and approved the E007 plan.” |
| Result and files affected | Added [ingest_development.py](../src/ingest_development.py) and [DATA_PROFILE.md](DATA_PROFILE.md); extended [ingest_match.py](../src/ingest_match.py), [test_ingest_match.py](../tests/test_ingest_match.py) and this log. Existing schema unchanged. Seven ZIPs, selected JSON, per-file reports and the generated development database are local and Git-ignored. No 2025–2026 records accessed. |
| Commands and automated tests | `.\.venv\Scripts\python.exe -B -m src.ingest_development --through 2018`: 60 imported. `.\.venv\Scripts\python.exe -B -m src.ingest_development`: 399 added; full rerun reported all 459 unchanged and no failures. `.\.venv\Scripts\python.exe -B -m pytest -q tests`: **8 passed in 0.69s**. |
| Validation | `git check-ignore -v` verified the planned paths before download; the final `git check-ignore` check matched all 470 actual data paths tested, and `git ls-files -- data` listed none. Python and SQL reconciled all 933 innings against source JSON and found no duplicate delivery IDs or broken links. Codex cross-checked six innings across six development seasons against published scorecards. `Get-FileHash` confirmed the original E006 database checksum was unchanged. |
| My verification | Owner reviewed and approved the plan. In the 2026-12-20 follow-up, the owner reported writing an initial SQL aggregation and correcting its syntax with help from ChatGPT outside Codex. The owner ran the corrected query for match 1370353 (2023 final), grouped and ordered by innings number: GT had **122 delivery records, 210 batter runs, 4 extras and 214 total runs**; CSK had **94 delivery records, 166 batter runs, 5 extras and 171 total runs**. Both totals matched the published scorecard. The owner checked `target_json`, confirmed CSK's revised target of **171 runs in 15 overs**, and explained the distinction between an officially shortened innings and an ordinary early finish. The owner independently reran the automated tests: **8 passed in 0.38s**. |
| Problems and corrections | The initial sandboxed 2018 download returned “Unable to connect to the remote server”; retried successfully with approved escalation. Used the existing E006 Python environment with escalation for the known launcher restriction. No schema changes or data repairs were needed. Three 2024 no-play fixtures had no indexed file; reported separately from failures. |
| Session proof | Pending owner-supplied screenshot or approved session record. |
| Commit | Pending; no commit or push performed. |
| Status | Implementation, Codex verification and owner verification of the E007 exercise complete; commit and session proof pending. |
