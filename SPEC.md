# Matchup Room: Specification

**Pitch:** An IPL opposition planning tool that tells you which matchups not to trust.

**Tagline:** Can you trust this matchup?

**Target user:** A cricket performance or opposition analyst preparing for an IPL match, and coaches who use their reports. This is our intended audience, not a claim that professional teams have validated the product.

**Problem:** Matchup statistics can look convincing even when they are based on very few deliveries. The app should distinguish meaningful historical signals from weak evidence and test whether its findings persist in later seasons.

**Working dates (December 2026):** Feature freeze 22 Dec; finish by 25 Dec; submit by 27 Dec. The 27 Dec deadline is the owner's date from their invite; re-check it against the official form. Before submission, also confirm the official lifecycle stages, Evidence Pack requirements and rules on outside assistance (confirm the outside-assistance rules before starting contest work).

## Questions the app must answer
1. How has each batter performed by phase and bowling type, compared with the league in the same seasons?
2. How much should each finding be trusted, and why?
3. Did weaknesses found from past seasons persist in the next season?

## Scope (P0 only)
- Repeatable data pipeline, bowling-style mapping and data validation.
- Season-adjusted batter view, explainable trust rating and historical backtest.
- Opposition selection, likely batter selection and a downloadable one-page match plan.
- Automated tests, live app or runnable release, README, evidence log and final Codex Evidence Pack.

Out of scope: ML, win or score predictions, live data, chatbot, playing XI optimisation, Power BI, individual batter-vs-bowler analysis, venue analysis, video analysis and other leagues. Do not add optional features during the competition.

First milestone: one batter, one bowling type, correct numbers, a trust label and one historical backtest season, working end to end using development data only.

## Application screens and acceptance criteria
1. **Match Setup:** Select an opposition IPL team and likely batters from historical squad/match data, with manual selection/editing. Show the data cutoff and do not present historical selections as confirmed current lineups. No venue filter or venue-adjusted claims in V1.
2. **Batter Analysis:** Show a phase-by-bowling-type grid with balls faced, matches, seasons, runs, strike rate, league benchmark, raw and shrunk gaps, dot %, boundary %, bowler-attributed dismissals, trust label and a short explanation. Show the batter's own usual scoring level as context. Mark unavailable values as N/A.
3. **Match Plan:** Group findings by batter into supported signals to consider, cautionary signals, insufficient evidence and no clear signal. Provide a one-page downloadable print-ready HTML file (decided: no PDF library in V1; the user prints or saves to PDF from the browser). It must contain the selected opposition and batters, data cutoff, relevant phase and bowling style, key statistics and sample sizes, trust reasons, limitations and source credit. Prioritise the most useful signals if space is limited and point to the full batter view. Do not force a recommendation where evidence is weak.
4. **Backtest Results:** Show evaluation seasons, method comparisons, results by trust label, counts of tested and untestable flags, persistence rates, average future gap, sample sizes and written limitations (no precise persistence intervals in V1). Clearly distinguish development results from final hold-out results.
5. **Method & Data:** Explain metrics, thresholds, data sources, bowling-style coverage, exclusions, limitations and the final frozen method version.

## Data
- Cricsheet IPL JSON, seasons 2018–2026, subject to availability and completeness. Credit Cricsheet and include the Open Data Commons Attribution License notice. Verify the source and licence before publishing processed data. Raw files are not committed.
- Record download date, source URL, archive checksum or equivalent snapshot identifier, season coverage and missing files. Use a reproducible ingestion process.
- Player IDs from the match registry and Cricsheet Register. Join on ID, never display name. Handle team/player aliases and season labels consistently.
- Bowling style is not supplied in the standard ball-by-ball records. Verify source, usage terms and redistribution rights before using a mapping. Do not scrape sites. Keep source and date checked per mapping entry.
- Proposed groups: right-arm pace, left-arm pace, off spin, leg spin, left-arm orthodox, left-arm wrist spin and unknown. A bowler's usual style is not proof of the actual variation delivered on a ball.
- **Decision deadline 13 Dec:** if reliable detailed bowling-style metadata cannot be secured by 13 Dec, switch to a documented pace-versus-spin classification from verified sources. If that is also unavailable, restrict the analysis to reliably classified bowlers and disclose coverage. Do not keep searching beyond this date.
- Fallback: sourced manual mapping of bowlers covering most deliveries, or a documented pace vs spin grouping if sufficient reliable metadata exists. Unknown stays unknown; do not infer a style from player names or statistics. Report mapped share of deliveries overall and by season for the relevant analysis period. Unknown styles do not produce style-specific weakness flags.
- Store clean matches, deliveries, wickets, players and bowling-style tables in SQLite. Keep distinct delivery and match IDs; allow multiple wicket records where appropriate. Preserve extras and non-boundary indicators needed for verification.
- Development data: 2018–2024. Initial history: 2018–2020. Tune with chronological test seasons 2021–2024 only. Hold-out: 2025–2026, subject to availability. Downloading/isolating hold-out files and confirming file availability is permitted; do not inspect their performance, matchup sample sizes, mapping coverage or outcome distributions to choose the method. Any strictly structural check must not expose outcome summaries or influence tuning.

## Definitions (verify against source conventions and scorecards before freezing)
- Phases for standard 20-over innings: Powerplay overs 1–6, Middle 7–15, Death 16–20 (Cricsheet zero-based indices 0–5, 6–14, 15–19). Exclude super overs. Flag and exclude innings with officially reduced over limits from V1 phase analysis; an ordinary successful chase or all-out innings ending early is not automatically a shortened innings. Document exclusions and counts. Exclude abandoned/no-result matches from analytical samples in V1; keep source records for reconciliation where available. Verify how to identify these cases during profiling.
- Balls faced: deliveries to the batter except wides (no-balls count under the proposed batting-statistics convention). Runs: runs off the bat only. Do not use the count of legal bowling deliveries as the batting denominator. Verify unusual extras against published scorecards.
- Strike rate = 100 × batter runs / balls faced.
- Dot % = 100 × balls faced with zero runs off the bat / balls faced. Label as **batter dot %**; this is not necessarily zero total team runs.
- Boundary % = 100 × balls faced hit for a boundary four or six / balls faced. Exclude fours/sixes marked as non-boundaries.
- Dismissals: only wickets credited to the bowler and attributable to the batter being analysed; exclude run-outs and other non-bowler dismissals. Account for bowler-credited dismissals on wides (e.g., stumping) even though wides do not increase balls faced. Verify wicket-kind mapping against source conventions.
- Optional display of balls per dismissal = balls faced / bowler-attributed dismissals; N/A when there are no dismissals. Dismissals are descriptive and do not drive V1 trust labels.
- Count distinct matches and seasons with balls faced in the slice. When balls faced = 0, display N/A for rates and do not compute gaps or flags; show available dismissal counts separately. Never substitute zero for missing or undefined metrics.
- Use the same eligibility rules for batter metrics and league benchmarks. Document and test edge cases, including wides, no-balls, run-outs, non-boundary fours/sixes, shortened innings, duplicate IDs and missing styles.

## Benchmark and personal context
The following methodology and numerical thresholds are provisional until checked on development data and approved by the owner.

- A slice is one batter × phase × bowling-style group over the selected historical window.
- League benchmark: pooled strike rate (total runs divided by total balls, multiplied by 100) of all batters in the same season, phase and bowling style. Do not average individual strike rates without weighting. Post-competition improvement, not part of V1: exclude the target batter from the benchmark (league totals minus their totals) to avoid self-comparison.
- `expected_runs = sum(batter_balls_in_season × league_SR_in_season / 100)` over seasons with a valid benchmark.
- `gap = 100 × (actual_runs - expected_runs) / balls` (negative means slower than the relevant league). Use a consistent set of observations in actual runs, expected runs and balls. Do not silently treat a missing benchmark as zero; disclose excluded observations and mark insufficient/unavailable if appropriate.
- Also display the batter's own strike rate in the same phase across other known bowling types over comparable seasons, with balls faced. Prefer season-matched weighting if feasible. If no comparator is available, show N/A. This is context, not an additional trust rule in V1.
- A below-league gap is a historical low-scoring signal, not automatically a unique bowling-type weakness. Avoid stronger tactical wording where the batter is generally slow.

## Trust rating (provisional; tune on test seasons 2021–2024 only)
1. Shrink small samples towards the league: `shrunk_gap = gap × balls / (balls + k)`, starting with `k = 60`.
2. Measure uncertainty: resample whole match-level contributions with replacement approximately 2,000 times using a fixed random seed (proposed seed 42). Recompute the **raw season-adjusted gap** each time, using the previously calculated season benchmarks as fixed references. Use the 5th and 95th percentiles for a 90% bootstrap interval. Document this as conditional on those benchmarks; do not call it a probability that a tactic will work. Return unavailable for an undefined interval; never award High trust on an unavailable interval.
3. Compute a separate weakness flag when `shrunk_gap <= -10`. Then apply the following labels in order, top to bottom:
   - **Low:** under 30 balls, under 10 distinct matches, or fewer than 2 seasons. Display "not enough evidence" whether or not the weakness threshold was crossed. Do not recommend action on this basis.
   - **No clear signal:** enough data but the weakness threshold is not crossed. This is not proof of strength.
   - **High:** flagged; at least 90 balls; at least 3 qualifying seasons (each with 10+ balls and a valid benchmark); the entire 90% raw-gap interval is below zero; and the season-specific raw gap is negative in at least two thirds of qualifying seasons.
   - **Medium:** all remaining flagged cases that passed the minimum-evidence rule. Explain which High criteria are not met.
   - If no valid gap can be calculated, show insufficient/unavailable evidence rather than assigning a weakness flag.
4. Show balls, matches, qualifying seasons and the actual reasons for the label. Count labels early using development data. If High is rare, investigate broader sourced style groups without cherry-picking thresholds. Record all changes before freezing. Never lower thresholds merely to manufacture more High labels.

## Backtest
Question: if we flagged a historical low-scoring pattern before a season, did it persist during that season?

- For each test season T, build candidate slices, flags, benchmarks and labels using only data from seasons strictly before T. Use expanding history from 2018 by default; a shorter history window may be compared on development seasons only, and must be frozen before final evaluation.
- Evaluate a candidate in T only when the batter faces at least 12 balls in the same slice and a valid test-season league benchmark exists. Persisted = raw season T gap below zero. Also report average future gap. The season T benchmark is used only to score outcomes, never to create pre-season flags.
- Compare the following approaches on the same candidate universe, test seasons, eligibility rules and outcome definition:
  1. Base rate: share of evaluable historical candidate slices below league in T, flagged or not.
  2. Raw rule: flag if historical raw gap is <= -10, without a minimum-evidence filter beyond computability.
  3. Sample-size-only rule: same raw-gap threshold, plus at least 30 balls, 10 matches and 2 seasons.
  4. Matchup Room: shrunk-gap flag, with High/Medium as supported/cautionary signals; Low flagged cases reported separately as diagnostics, not tactical recommendations.
- Report by method and trust label: candidate count, total flags, tested flags, untestable flags (including missing data/insufficient test balls), persistence count and rate, average future gap and share of candidates flagged. Use persistence count / tested flags as the rate; undefined denominators display N/A. Report sample counts alongside rates. This prevents an apparently successful method from hiding that it flags almost nothing.
- V1: report persistence counts and rates with their sample sizes, and state plainly that repeated observations of the same batter are not independent. Do not present precise intervals. A batter-cluster bootstrap for persistence rates is a post-competition improvement, not part of V1. The match-level bootstrap inside the trust rating stays in V1.
- Tune k, thresholds, grouping, history window and evaluation choices on test seasons 2021–2024 only. Write the final methodology/parameters and commit them before exposing 2025–2026 performance outcomes. Run the held-out evaluation once after freezing. For 2026, the frozen rolling method may use 2025 as historical input, but no tuning or method changes may follow the 2025 evaluation; disclose this rolling design. If either hold-out season is unavailable, report it honestly.
- Report negative or weak results. A necessary bug fix after hold-out access must be documented with its impact; do not present a repeated evaluation as a pristine unseen test. Do not imply persistence proves a tactic wins matches. Multiple tested slices and captain/bowler selection can introduce bias; V1 does not adjust for opposition bowler quality or venue.

## Stack and architecture
- Python, pandas, NumPy, SQLite (core metrics and benchmarks in SQL), Streamlit, pytest, GitHub Actions. Ask the owner before adding any dependency, including PDF-generation packages.
- Bronze = raw source files unchanged (git-ignored); Silver = validated relational SQLite tables; Gold = SQL aggregations and match-level contributions; statistics and backtesting in Python; Streamlit displays results without duplicating metric logic.
- Use reproducible scripts and one documented rebuild command. Keep a lightweight processed dataset or reproducible release available to the live app only if redistribution rights permit. Record source version and configuration. Keep hold-out analysis gated during development.

## Quality and completion criteria
- Tests cover metric definitions, benchmark arithmetic, shrinkage, label boundaries, missing/unknown styles, invalid joins, zero denominators, exclusions and data leakage. Changing future-season data must not change an earlier flag.
- Validate uniqueness, player-ID joins, delivery counts and innings totals against source data; explain exceptions such as penalties, DLS and ties. Stop or explicitly quarantine invalid records; no silent dropping or duplication.
- Owner checks at least five published scorecards from different development seasons and records comparisons. Keep hold-out performance checks until after method freeze.
- One documented command rebuilds the database; tests pass and GitHub Actions runs automatic checks. The live URL works signed out, or a runnable release is provided if hosting fails; README includes setup, sample report, method, actual results and limitations.
- Public GitHub repository has meaningful commit history, AGENTS.md, README, source attribution/licensing and no secrets or unlicensed data. A final Codex Evidence Pack links actual sessions, model/effort choices, commits, test results, decisions and all official lifecycle stages. The evidence log is not a substitute for the final pack.
- Confirm the official contest submission format and rules. Keep outside-Codex planning separate from actual Codex evidence. Save submission confirmation.
- Owner can explain each core metric, the trust label, backtest and limitations in plain language.
