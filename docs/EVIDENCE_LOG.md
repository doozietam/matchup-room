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

## E008 — Bowling-style research, owner validation and development mapping

| Field | Record |
| --- | --- |
| Date and lifecycle | 20 and 23 December 2026 · Understand, Review, Build, Test and Document |
| Prompt and selection reason | This chat's E008 source-audit, independent-workbook, validation and final implementation approvals. Owner chose pace/spin with dated sources and approved 20 additional labels while retaining Warner as Unknown. Model selection reason not confirmed. |
| Owner's independent contribution | Researched all 21 previously unclassified bowlers in a separately saved workbook, corrected their own findings, and recorded unavailable publication dates as N/A. Owner reviewed and accepted Codex's validation and authorized implementation. |
| Codex work and capabilities | Used public source research and historical MediaWiki revisions in approved earlier audits; created the empty research template from the audit; validated the owner's completed workbook against stable identities and dated sources. In the implementation turn, used local PowerShell, Node, Python, SQLite and pytest; no new source queries. |
| Result and files | Added [loader](../src/map_bowling_styles.py), [schema](../sql/bowling_styles.sql), [tests](../tests/test_map_bowling_styles.py), [methodology and SQL exercise](BOWLING_STYLE_MAPPING.md), and this entry. Normalized mapping, preparation helper, research evidence and development database remain ignored. No raw source profile text copied into the derived bundle. Public redistribution not cleared. |
| Commands and verification | `node data/restricted/e008/prepare_mapping.cjs`: 282 retrospective and 805 player-season rows prepared. `python -B -m src.map_bowling_styles`: two identical runs; 109,416/109,418 eligible retrospective and 107,330/109,418 pre-season. Read-only SQLite independently checked the keys, dates, Warner's Unknown and 110,460 distinct delivery rows after both joins. `python -B -m pytest -q tests`: 18 passed in 0.93s. Git ignore verified. |
| My verification | Owner independently queried Cricsheet ID `dcce6f09` for 2020: style `unknown`, source date `2020-09-17`, cutoff `2020-09-19`, reason “both pace and spin in the same field.” Joining deliveries with the pre-season mapping returned `('unknown', 2)`. Owner independently ran pytest: **18 passed in 0.58 seconds**. Owner confirmed Git status showed the five expected changed or untracked files. |
| Problems and corrections | Sandboxed venv launcher could not access its existing base executable; the approved invocation succeeded. Validation retained conflicts separately and did not treat undated sources as historical. The owner's workbook was unchanged, verified by matching its checksum. No hold-out records used. |
| Observed implementation timestamps | 23 December 2026, approximately 20:52–20:57 IST (tool observations, not exact session boundaries). |
| Session details | Model, reasoning effort, token usage, selection reason and session proof unconfirmed; pending. |
| Public seed follow-up (23 December 2026) | Owner approved a release-safe seed without new player research. Codex used the existing licence and revision audit to publish only normalized Wikipedia-derived facts and Cricsheet IDs in [public seed v1](../data/seeds/bowling_styles.v1.json), with revision-level attribution. The full private mapping, workbook and research inputs remain excluded. Added fresh-clone setup and tests for explicit Unknowns, source filtering and cutoff enforcement. |
| Isolated public build | Used only the public-build files and seven cached 2018–2024 Cricsheet archives in a temporary directory. Ingested 459 matches from scratch, then ran `python -B -m src.map_bowling_styles --mapping data/seeds/bowling_styles.v1.json`. Eligible coverage: 108,486 retrospective and 106,400 pre-season of 109,418. These are not the full private audit's counts. `python -B -m pytest -q tests`: **22 passed in 0.59s**. This verified the pinned archive snapshot, not a fresh network download. No hold-out data accessed. |
| Owner verification (public seed v1) | Owner independently reran the test suite: **22 passed in 0.64 seconds**. They reviewed Git status and confirmed the seven expected changed or untracked files. They approved public seed v1 as the default dataset for subsequent analytics and backtesting; historical backtests use its pre-season classifications, not retrospective labels. |
| Commit and status | Development implementation and independent verification are in `ee86ee0`. Public seed follow-up verified and approved by the owner; uncommitted. No commit or push was performed. |

## E009 — Development matchup metrics and benchmark engine

| Field | Record |
| --- | --- |
| Date and lifecycle | 23 December 2026 · Plan, Build, Test, Document |
| Task and capability | Read-only planning followed by owner-approved implementation. Used repository inspection, public scoring sources and development IPL reports, PowerShell, Node, Python, SQLite and pytest. |
| Original prompts | This chat's “For E009, propose a concise implementation plan” and “I have reviewed and approved the E009 implementation plan.” |
| Selection and scope | Owner approved the plan and requested verification of no-ball and dismissal conventions, pooled personal comparisons over overlapping seasons, public seed v1 only, retained match/season contributions, and N/A for undefined values. No trust ratings, backtest execution or hold-out performance access. |
| Files and result | Added [metric views](../sql/matchup_metrics.sql), [benchmark query](../sql/matchup_summary.sql), [read-only runner](../src/matchup_metrics.py), [edge-case tests](../tests/test_matchup_metrics.py) and [methodology and independent exercise](MATCHUP_METRICS.md); updated this log. Existing database, private E008 mapping and public seed were not changed. |
| Automated verification | `python -B -m pytest -q tests`: **33 passed in 0.77s**. `python -B -m src.matchup_metrics a4cc73aa --first-season 2023 --last-season 2024` completed on development data. Read-only SQL confirmed public coverage and exclusions; independently recomputed expected runs from the season inputs. |
| Scoring and match verification | NZ Cricket and NSW scoring manuals plus official IPL development reports. Raw JSON independently reconciled Samson's middle-overs pace slice in match 1422122 (20 runs, 8 balls, two dots, three boundaries; nine delivery records) to SQL, and the whole innings to the IPL's 82 off 52. Checked the wide stumping in match 1426310 and non-credit for a run-out in match 1422119. Season benchmark: 187 actual vs 191.46 expected off 131 balls, 2023–2024. |
| My verification | On 24 December 2026 the owner attempted the SQL aggregation independently, then corrected syntax, column names and connection issues with help from ChatGPT outside Codex. The owner's query against the SQL delivery view for Andre Russell's death-overs pace slice in match 1422121 returned 17 delivery records, four distinct overs, 44 runs, 14 balls faced, zero batter dots, seven boundaries and zero dismissals. The match aggregate agreed on the metrics it exposes. This was a delivery-view-to-match-aggregate check, separate from Codex's earlier raw JSON reconciliation of Sanju Samson. The owner independently ran pytest: **33 passed in 1.22 seconds**. |
| Problems and corrections | The sandbox could not access the existing venv's base Python executable; approved invocation succeeded without installing packages. |
| Model, effort, selection reason, token usage and session proof | Unavailable here; owner confirmation and proof pending. |
| Commit and status | No commit or push. Implementation, Codex verification and owner verification complete. |

## E010 — Trust rating and shrinkage

| Field | Record |
| --- | --- |
| Date and lifecycle | 24 December 2026 · Plan, Build, Test, Document |
| Task, capability and original prompts | This chat's “For E010, propose a minimal implementation plan” and “I have reviewed and approved the E010 trust-rating plan.” Used read-only repository inspection for planning, then PowerShell, Python, SQLite and pytest for the approved development implementation. |
| Owner's methodological decisions | Use benchmarked observations; keep specification thresholds without tuning; use 2,000 season-stratified draws, seed 42, linear percentile interpolation and fixed single-match seasons. |
| Result and files affected | Added [trust engine](../src/trust_rating.py), [contribution query](../sql/trust_contributions.sql), [unit tests](../tests/test_trust_rating.py), and [methodology and unanswered exercise](TRUST_RATING.md); extended the [E009 integration tests](../tests/test_matchup_metrics.py) and this log. Uses public seed v1 and leaves the database unchanged. Separate historical entry point forces pre-season labels and excludes test-season and later inputs. |
| Verification | `python -B -m pytest -q tests`: **49 passed in 1.23s**. `python -B -m src.trust_rating a4cc73aa middle pace --first-season 2023 --last-season 2024`: No clear signal; 131 balls, 22 matches, two qualifying seasons; 187 actual vs 191.46 expected; raw gap −3.40, shrunk −2.33, 90% raw interval [−28.44, +18.46]. Read-only reconciliation matched E009 and an identical second bootstrap. Synthetic tests changed test-season and later inputs without changing the historical rating. |
| Problems and corrections | Sandboxed venv launcher could not access existing base Python; approved invocation succeeded without installing packages. |
| My verification | On 24 December 2026 the owner completed the hand-calculation exercise, correcting their initial raw strike-rate gap with help from ChatGPT outside Codex. Verified expected runs of 15 and 21, 27 actual runs, a raw gap of −30, a shrunk gap of −10, a weakness flag of Yes, and a Medium rating. The owner explained that the minimum sample requirements were met, but the High-trust ball and qualifying-season requirements were not. The owner also independently ran pytest: **49 passed in 1.21 seconds**. |
| Model, reasoning effort, selection reason, token usage and session proof | Unavailable here; owner confirmation and session proof pending. |
| Commit and status | No commit or push. No threshold tuning, backtest execution, hold-out data access or UI work. Implementation, Codex verification and owner verification are complete. |

## E011 — Expanding-window development backtest

| Field | Record |
| --- | --- |
| Date and lifecycle | 24 December 2026 · Plan, Build, Test, Document |
| Task, capability and original prompts | This chat's “For E011, propose a minimal development-period backtesting plan” and “I have reviewed and approved the E011 development backtest plan.” Used PowerShell, Python, SQLite, pytest and Node for independent audit reconciliation. |
| Scope and owner decisions | Four test seasons (2021–2024), common training-only candidate selection, public pre-season seed v1, unchanged thresholds; High and Medium shrunk flags combined and separate, Low diagnostic only. No hold-out data, UI, or tuning. |
| Result and files affected | Added [backtest runner](../src/backtest.py), [training query](../sql/backtest_training.sql), [outcome query](../sql/backtest_outcomes.sql), [backtest tests](../tests/test_backtest.py) and [methodology and results](DEVELOPMENT_BACKTEST.md). Reused [E010 trust logic](../src/trust_rating.py), exposing its exact raw flag and sample check to the backtest; updated [trust tests](../tests/test_trust_rating.py) and this log. |
| Automated verification | `python -B -m pytest -q tests`: **58 passed in 2.21s**. Synthetic tests cover expanding windows, exact threshold boundaries, missing slices/benchmarks, zero denominator, zero future gap and test/future-data isolation. `python -B -m src.backtest --include-audit`: four folds, 3,983 candidate-season records. Independently reconciled all 95 summary rows against the audit in Node; Samson's 2024 historical and outcome values also matched standalone E010 and E009 queries. No persistent database writes. |
| Findings | Pooled persistence was 574/1,069 (53.70%) base, 241/370 (65.14%) raw, 111/169 (65.68%) sample-size-only, and 85/129 (65.89%) shrunk High+Medium. The shrunk comparison flagged fewer candidates and did not show a consistent improvement across folds. The methodology records all counts and missing reasons. |
| Problems and corrections | Sandboxed venv launcher could not reach existing base Python; the approved invocation succeeded without installing packages. No policy or methodology changes. |
| My verification | On 24 December 2026 the owner completed the hand-calculation exercise. They correctly identified two tested and one untestable flag and corrected the persistence calculation with help from ChatGPT outside Codex. Verified: 100% flag coverage, two tested flags, one untestable flag, one persistent weakness and 50% persistence. The owner independently reran pytest: **58 passed in 1.55 seconds**. |
| Model, reasoning effort, selection reason, token usage and session proof | Unavailable here; owner confirmation and session proof pending. |
| Commit and status | No commit or push. Implementation, Codex verification and owner verification complete. |
