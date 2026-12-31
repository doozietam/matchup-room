# Development timeline

**Window audited:** project activity from 15 December 2026; audit work performed 30–31 December 2026. Times are IST unless UTC is explicitly shown. This timeline combines E-log claims, the supplied prompt/session records and Git history; it labels owner-verified activities rather than treating every log record as a successful result.

| Date / evidence | Work and human–Codex division | Traceable artifacts |
|---|---|---|
| 15 Dec, 21:48 — E001 | First project request: read-only project understanding and statistical/data risks. The project concept/spec/working instructions were prepared with outside-Codex assistance. Codex reviewed and proposed a plan; no implementation was authorized in that turn. Screenshot evidence is available. | E001 screenshot pair; first prompt UTC 16:18:03 and turn context UTC 16:18:06.245; initial repo documents. |
| 15–18 Dec — E002–E005 | Repository preflight, competition requirements and SQLite ignore correction were directed by the owner. E005 was a guided single-match JSON learning exercise; the owner attempted the first-over counts and Codex checked the provided JSON and clarified legal-ball/player-ID details. E002–E005 are not separately recorded in the checked-in E-log; only E005 screenshots are in the supplied image folder. | Git `691d2c0` for SQLite companion-file ignore patterns; E005 screenshot pair. Earlier full prompts are in the private request export where exact text is present. |
| 18–19 Dec — E006 | Codex proposed and implemented a minimal, reusable single-match SQLite ingester, schema and tests. The owner authorized local Python/pytest setup, then independently ran 4 tests and imported 249 delivery records; later owner SQL verified the first over. | `5ef9a78`; `sql/schema.sql`, ingest module/tests; E006 in evidence log. |
| 19–20 Dec — E007 | Owner approved 2018 pilot then 2018–2024 development-only ingestion. Codex added bulk ingestion, safe reruns, accounting and profiling docs. Owner independently checked a published 2023 final scorecard/target and ran 8 tests. | `8002f1b`; `docs/DATA_PROFILE.md`; E007. Seven archive hashes and 459 matches documented. |
| 20–23 Dec — E008 | Owner approved bounded source research and then manually researched the 21 remaining bowlers. Codex audited public sources, validated owner findings, preserved Unknowns and produced public seed v1 separately from private mapping research. Owner verified an Unknown case and tests; owner-approved seed was committed. | `ee86ee0`, `25fc471`; `docs/BOWLING_STYLE_MAPPING.md`, seed JSON; E008. |
| 23–24 Dec — E009–E011 | Owner approved frozen metric choices and test/backtest comparisons. Codex implemented SQL metrics, season-weighted benchmarks, shrinkage/trust and expanding-window development folds. Owner performed independent Russell/Dhoni SQL exercises and hand calculations; explicitly noted where corrections were assisted by ChatGPT outside Codex. | `3810e46`, `e7e8a57`, `e02116b`; metric/trust/backtest docs; owner reports 33, 49 and 58 tests at respective milestones. |
| 25–26 Dec — E012–E016 | Codex built the Streamlit workspace and refined it through owner visual reports, fixed a startup import regression, produced the approved methodology freeze, CI and a verified public runnable bundle. Owner reconciled scorecards and approved the freeze. E015 remote workflow #1 was reported successful. E016 independently audited a release attribution blocker; Codex corrected the release-only DB attribution and loader. | `f42566a`, `0cf2f84`, `336d138`, `38b2cca`; `app/`, `releases/`, `docs/METHODOLOGY_FREEZE_V1.md`, E012–E016. |
| 26–27 Dec — E018–E019 | Owner approved a bounded direct batter–bowler history lookup. Codex implemented it, added tests and SQL exercise; owner independently verified Dhoni–Bumrah and 96 tests. PR #1 merged. A Cloud entrypoint import problem was reported; Codex fixed path initialization locally/on main, but a later successful hosted run was not established. | Feature `a7b36d1`, merge `f2f8dc0`; startup fix `5e51270`; README and E018/E019. |
| 27–29 Dec — E020 | Owner approved a visual, educational and saved-evidence extension. Codex implemented the Home page, themes, educational page, saved pair-phase comparisons and iterated on accessibility/layout based on owner reports. Owner confirmed the worked example and final 101-test run. E020 was merged as PR #2. | `2c93b19`, merge `47d24ea`; `app/workspace.py`, `app/presentation.py`, styles and tests; E020. |
| 29–30 Dec — E021 | Owner requested only a print-export refinement on a separate branch. Codex changed export presentation, CSS and export tests; browser/PDF checks were recorded. Owner reviewed and approved the one-page A4 examples and omission disclosure. Final feature commit `d3abd7a` and evidence commit `b54cf5e` are on this local branch only in the inspected Git refs. | `app/match_plan.py`, `app/print_brief.css`, `tests/test_workspace.py`, E021. Final logged test: 102 passed; not rerun for this pack. |
| 30–31 Dec — evidence audit | This audit read project docs/Git, inspected the supplied export/session metadata and screenshots, reconciled counts, and prepared redacted derivative evidence tables/reports. It did not edit application code, rerun pytest, query held-out performance, refresh remote GitHub refs or verify Cloud. | This evidence-pack draft and source inventory. |

## Git milestones (project window)

| Short hash | Date (IST from Git) | Milestone |
|---|---|---|
| `691d2c0` | 16 Dec | Ignore SQLite companion files |
| `5ef9a78` | 19 Dec | Single-match ingestion |
| `8002f1b` | 20 Dec | Development ingestion |
| `ee86ee0` / `25fc471` | 23 Dec | E008 implementation / public seed |
| `3810e46` / `e7e8a57` / `e02116b` | 24 Dec | E009 metrics / E010 trust / E011 backtest |
| `f42566a` | 25 Dec | E012 application |
| `0cf2f84` / `336d138` | 26 Dec | Methodology freeze / CI |
| `38b2cca` | 26 Dec | Release bundle |
| `a7b36d1` / `f2f8dc0` | 26 Dec | Head-to-head feature / PR #1 merge |
| `5e51270` / `2c93b19` / `47d24ea` | 27–29 Dec | E019 entrypoint / E020 workspace / PR #2 merge |
| `d3abd7a` / `b54cf5e` | 30 Dec | E021 export / E021 evidence; local branch only |

Commits made before the first project prompt are excluded. The existing E-log does not itself contain standalone E001–E005 or E022–E026 sections.
