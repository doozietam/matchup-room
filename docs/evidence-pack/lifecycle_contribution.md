# Codex contribution across the lifecycle

This report attributes work to the evidence that supports it; the owner retained decision authority and independently checked selected results.

| Lifecycle area | Codex contribution | Owner contribution / approval | Evidence |
|---|---|---|---|
| Problem definition and planning | Read-only review of project intent, intended user, metric risks and milestones; proposed small, approval-gated tasks. | Initial concept/spec/AGENTS were prepared with outside-Codex help; owner supplied competition rules, priorities and approval gates. | E001 and screenshots; `SPEC.md`, `AGENTS.md`; prompt/session index. |
| Research and technical design | Cricsheet structure/scorecard research, source terms and stable player identity review; investigated lawful bowling-style sources; documented definitions and leakage safeguards. | Owner approved scope and provisional choices; personally researched 21 bowlers and supplied source notes; chose/froze final method. | E005, E007, E008, E009, E013; `DATA_PROFILE.md`, `BOWLING_STYLE_MAPPING.md`, `METHODOLOGY_FREEZE_V1.md`. |
| Data ingestion and database | Built single-match then development ingestion, schema/validation, duplicate-safe reruns, profiling and a public release loader. | Owner supplied/verified one match, authorized environment setup, independently checked SQL and scorecards. | E006–E007, E016; `src/ingest_development.py`, `sql/schema.sql`, tests, archive checksums. |
| Analytical method and implementation | Implemented metrics, season-weighted benchmarks, personal context, shrinkage, trust, bootstrap and four expanding folds. | Owner approved conventions/thresholds, corrected examples and independently verified matchup and backtest calculations; approved freeze. | E009–E013; `sql/matchup_metrics.sql`, `src/trust_rating.py`, `src/backtest.py`, 95-row summary and freeze commit. |
| Streamlit application | Built the workspace, data-safe views, charts, export, head-to-head lookup, theme/presentation and regressions; fixed reported launch and layout bugs. | Owner repeatedly tested the application, found defects, directed visual changes and approved E012/E020. | E012, E018–E020; `app/`, `tests/test_workspace.py`; PR #1/#2. |
| Testing and QA | Added unit, edge-case, leakage, cache, report, release and AppTest regressions; ran suites during milestones. | Owner ran separate test suites, SQL exercises, scorecard checks and visual verification; these are separately labeled in E-log. | E006–E021; test files; CI run link in E015. |
| Version control and delivery | Helped prepare branch changes, release manifest/loader, workflow and deployment instructions; local E021 implementation. | Owner approved commit/push/merge/releases when stated and verified public release asset. | Git commits, PR #1/#2, `v1.0.0`, E015/E016/E018/E021. E021 is not in `origin/main` locally. |
| Documentation and evidence | Wrote data/method/release/README materials and E-log entries; this audit adds traceable summaries without altering originals. | Owner supplied independent verification details and authorized the final evidence-pack audit. | `docs/`, E-log E006–E021, this pack. |

## Contribution boundaries

- The source data and public seed provenance are documented; Codex did not create the raw cricket source records.
- The owner selected thresholds and approved the freeze. Codex implemented those decisions and tested them; the code is not evidence that Codex originated the statistical policy.
- The owner’s manual source research, SQL attempts, scorecard reviews and approvals remain human contributions, including occasions where the owner disclosed outside-ChatGPT assistance.
- Git commits are attributed to the repository author in Git metadata; they do not by themselves establish who authored each line. Session history and E-log descriptions provide process evidence, not a line-by-line authorship certificate.
