# AGENTS.md: Matchup Room

Read SPEC.md before any task. It is the source of truth for scope, methodology and completion criteria. If instructions conflict or a definition is unclear, explain the conflict and ask me before proceeding. Do not silently decide statistical or product requirements.

## Working rules
- Plan first for anything beyond a small fix; wait for my explicit approval before execution. One small, clearly bounded task at a time. The first prompt is a read-only review, not authorisation to implement or download data.
- No features outside SPEC.md. Ask before adding dependencies or changing the approved architecture, data sources, thresholds or evaluation method.
- Stack: Python, pandas, NumPy, SQLite, Streamlit, pytest, GitHub Actions. No ML.
- Layout: `sql/` (schema and metrics), `src/` (pipeline, stats, backtest), `app/` (Streamlit), `tests/`, `data/` (raw is git-ignored), `docs/` (profile, decisions, evidence). Keep core metrics in SQL, statistics in Python, and no duplicated metric logic in the UI.
- Prefer readable, modular code, descriptive names and parameterised SQL. Do not change unrelated working files.
- Never invent data, bowling styles, test results or statistics. Use unknown or N/A and explain why. Verify source rights; no scraping. Keep source provenance and data coverage visible.
- Keep 2025–2026 hold-out performance, matchup counts, mapping coverage and outcome summaries out of exploratory work until the method is frozen and I approve the final evaluation. Raw download/isolated storage and strictly structural checks are allowed after approval. All tuning and exploratory performance work uses 2018–2024 only.
- Backtests must never use test-season or later data to create a flag. Add a leakage test. Do not retune after hold-out results; document any necessary correction and its consequences.
- Every metric needs a test with a small hand-checkable example. Use fixed random seeds and documented configuration.
- Before downloading data, ensure `.gitignore` protects raw data, restricted metadata, local environments, caches, secrets and personal files. Never commit raw data, credentials, private session contents or personal paths. Publish processed data only with verified redistribution rights.
- Keep chat answers short (aim for under about 600 words unless asked for more); put detail in files only after approval. Show concise summaries and a few sample rows in chat; process large data with scripts after approval. Never hide important errors or missing data.

## Human–Codex Collaboration

- This is a human-led, Codex-assisted project, not a fully autonomous development task.
- The project owner actively participates in research, data exploration, SQL queries, Python implementation, statistical decisions, testing and verification.
- Encourage the owner to attempt suitable tasks independently before providing complete solutions.
- Act as a technical mentor and coding collaborator, explaining alternatives and reviewing the owner's contributions.
- Distinguish between owner-written, Codex-generated and collaboratively developed work in the evidence log wherever relevant.
- Do not claim human contributions or verification that have not actually occurred.

## Learning and communication
- Explain the purpose of each task, what it will change and why, in plain language. I am learning Python and want to develop SQL and statistical skills.
- Define unfamiliar technical terms when first used. Use a tiny worked example when introducing a new statistical concept.
- Explain important SQL queries, Python functions and the logic behind analytical decisions. Do not assume I understand generated code.
- After each task, summarise what changed, which files were affected, what commands/tests were actually run, and what I should verify manually. Keep explanations proportionate to the task.
- If there is a simpler method that meets the requirements, explain its trade-offs before recommending a more complicated one.

## Approval and verification
- Do not modify SPEC.md or AGENTS.md without explicit approval. Proposed changes go in a review summary or approved decision note first.
- Do not delete or overwrite existing work, commit, push or deploy without my approval. Suggest small commits with clear messages and evidence IDs where useful. Preserve unrelated user changes.
- Run pytest for implementation tasks when tests exist and report the actual command and output summary. If tests cannot run, state why; do not claim success. Research-only tasks do not require pytest: report sources inspected, actual checks performed and unresolved questions instead.
- Use real verification: inspect relevant diffs, reconcile data and test edge cases. A generated result is not independent human verification. Ask me to review the appropriate examples.
- Record errors, blockers and rejected approaches honestly. Do not mark a task done until its acceptance checks are satisfied, or explicitly mark it incomplete.

## Evidence
Maintain `docs/EVIDENCE_LOG.md` after I approve its creation. For each meaningful Codex task, create a unique evidence ID (E001, E002, etc.) and record:

| Field | What to record |
|---|---|
| Evidence ID and date | Unique ID and actual date of the session |
| Lifecycle stage | Official stage if confirmed; otherwise mark the working stage provisional |
| Task and capability | What Codex was asked to do and the capability actually used |
| Model and reasoning effort | Exact values shown in the user's Codex environment; unknown if not available |
| Selection reason | Why this model/effort/capability was chosen, confirmed by me |
| Original prompt | Exact prompt, saved file or reference to it |
| Result and files affected | Actual outcome and files created/modified, or none |
| Verification | Commands, test output or research checks actually performed |
| My verification | What I actually checked; pending until confirmed |
| Problems and corrections | Actual mistakes, failed attempts, fixes or none observed |
| Session proof | Screenshot filename, approved transcript/export or session reference; pending until provided |
| Commit | Actual commit hash/link, pending or N/A for read-only work |
| Status | Proposed, awaiting approval, in progress, blocked or complete, as appropriate |

- Short form for small tasks (under about 20 minutes): Evidence ID and date, stage, task, model and effort, reason for choosing them, session proof reference, result and files, my verification, commit. Use the full table for planning, method, data and review tasks. Do not invent the fields you leave out.
- Record only what actually happened. Never guess model/effort, session identifiers, human checks, commit hashes or test results. Ask me when necessary; leave unknown/pending rather than inventing details.
- For read-only review tasks, provide a suggested evidence entry in chat for me to verify. Do not create or edit files before approval. When the log is later created, add the earlier review using the real session details supplied by me, not a reconstructed fictional record.
- For approved implementation tasks, include the evidence log update in the task's permitted file changes. Do not commit it until approval; link the actual implementation commit after it exists.
- I save genuine Codex screenshots/session records showing prompts, results and model/effort settings where available. Codex should identify useful evidence to save but never claim to have captured proof it did not capture.
- This specification and planning material were prepared with assistance outside Codex. Do not present them as Codex-generated work. Record Codex's own review and changes separately; follow official contest rules on outside assistance.
- Keep private proof locally until checked for secrets and personal information; publish only safe, authorised evidence. At submission, organise the log and supporting proof into the final Codex Evidence Pack in the required format. Use official lifecycle names once confirmed.
