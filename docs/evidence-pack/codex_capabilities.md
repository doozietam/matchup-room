# Codex capability and tool-usage report

## Directly observed tool record

Across the selected session-file scope, **1,648 serialized `custom_tool_call`/`function_call` records** is the primary count: 1,603 records in the existing activity-summary scope plus 45 records from the Dec. 18 compressed stream. Scope comparisons explain the other reported totals: 1,603 excludes that compressed stream and the earlier overlapping Dec. 28 snapshot; 2,202 adds the earlier snapshot's 599 records to 1,603 but still excludes the compressed stream; 2,247 counts all 15 supplied session files, including both Dec. 28 snapshots and the compressed stream. These are serialized record counts, **not unique actions, successful executions, or proof of completed work**. A logged `completed` status describes the tool-call record lifecycle, not whether the underlying command succeeded. Success is credited only where a captured output, test result, Git object or owner report supports it.

The session logger stores the outer wrapper and, in some calls, nested tool detail. Tool inputs/outputs are deliberately not reproduced as a transcript because they can contain local paths, private identifiers or credentials. The related redacted turn table contains available user prompts and assistant final-answer text, but excludes reasoning and tool arguments; raw logs stay private. These text derivatives require owner privacy review before external submission.

## Capability evidence map

| Capability | Concrete work | Traceable evidence | Strength / caveat |
|---|---|---|---|
| Repository exploration | Read specs, SQL, modules, tests, Git diffs and data docs before each bounded milestone. | Session streams; E-log E001, E006–E021; Git history. | Strong evidence of workflow, but no exhaustive public transcript. |
| Planning and research | Cricsheet/source/licence review, bowling-style coverage, metrics and test plans. | E001, E007–E011, E013, E016; `DATA_PROFILE.md`, `BOWLING_STYLE_MAPPING.md`, `METHODOLOGY_FREEZE_V1.md`. | Codex research is separable from owner’s 21-player manual research and owner decisions. |
| Python / SQL implementation | Ingestion, seed loader, analytics/trust/backtest, Streamlit adapter/views, release loader, head-to-head query, print export. | Commits `5ef9a78`, `8002f1b`, `ee86ee0`, `3810e46`, `e7e8a57`, `e02116b`, `f42566a`, `38b2cca`, `a7b36d1`, `2c93b19`, `d3abd7a`. | Git records state changes, not authorship line-by-line; paired session evidence and owner acceptance add context. |
| Debugging | Corrected SQLite ignore, schema/scorecard interpretations, report validation, startup import, chart/header/layout and export pagination issues. | E-log E003/E006–E021; commits `691d2c0`, `5e51270`, `d3abd7a`; regression tests. | Some errors and corrections are documented, while not every failed call is indexed. |
| Testing and validation | Added/reran pytest and AppTest; scorecard/SQL exercises; release bundle checks. | Test modules; milestone results in E-log; E015 workflow URL; E007/E013/E018 owner exercises. | Distinguish Codex-run results from independent owner runs. No fresh tests were run for this pack. |
| Browser/app work | Streamlit startup and view checks, charts, user interaction, HTML download and Edge PDF rendering. | E-log E012, E019–E021; local preview artifacts; `js` wrapper records. | E021 local previews available. Current hosted deployment and some responsive/browser claims remain historical/owner-reported. |
| Git/release/CI | Feature branches, commits, two merged PRs, workflow, release manifest and tag preparation. | `git log`, `v1.0.0`, PR #1/#2 merge commits, `.github/workflows/ci.yml`, E015/E016. | Current remote refs were not refreshed. E021 is local-only. |
| Documentation/evidence | README, data/method docs, freeze, release guide, E-log and this draft pack. | `README.md`, `docs/`, commits above. | Final pack still requires owner privacy and submission-format review. |

## Human direction and limits

The owner established scope and approval gates, resolved provisional statistical decisions, manually researched remaining bowling styles, performed independent SQL/scorecard/calculation checks, reported UI bugs, chose models/effort for some reviews, approved the method freeze and verified milestones. Codex implemented and tested within those approvals. The initial concept and specification were prepared with outside-Codex assistance. This is not autonomous Codex authorship, and no claim is made that a completed tool call itself produced a successful result.
