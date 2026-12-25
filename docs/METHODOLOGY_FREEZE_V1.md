# Methodology freeze v1 — approved

**Status: frozen for V1 by explicit owner approval on 26 December 2026 (IST).** Records the approved E009–E011 rules, not a new fit or an authorisation to access hold-out data. Development only; no 2025–2026 implementation or evaluation is included. Analytical reference: E009 `3810e46`, E010 `e7e8a57`, E011 `e02116b`, with the approved V1 UI at `f42566a`. Freeze commit pending: after committing, record the full hash or permalink of the commit that first contains this approved document in E013 and the Evidence Pack; do not amend that commit to insert its own hash. Reference verification runtime: Python 3.14.11, SQLite 3.50.4, Streamlit 1.58.0.

## Inputs and eligibility

- Use Cricsheet Men's IPL JSON for 2018–2024, joining players by Cricsheet ID. Calendar year comes from match date, so source label `2020/21` maps to 2020. Keep the Cricsheet [ODC-BY 1.0 attribution](DATA_PROFILE.md). The audited snapshot contains 459 matches. Do not automatically update archives when the upstream bytes change.
- Use [public seed `e008-public-v1`](../data/seeds/bowling_styles.v1.json), SHA-256 `e964dd6763fcc8565153a9c7311c6d35b2e67018b3041bf2557944ea15be3607` (LF). Mapping and source credit are in [E008 documentation](BOWLING_STYLE_MAPPING.md). Pace or spin represents a bowler's usual style, not the actual delivery variation. Unknown stays in eligible coverage, not style slices. Use retrospective labels for descriptive analysis only; historical folds use the season's pre-season label with a source dated strictly before the first match day (UTC cutoff). Never fill a historical gap using a retrospective label or private mapping.
- Standard phases: Powerplay 1–6, Middle 7–15, Death 16–20 (Cricsheet indices 0–5, 6–14, 15–19). Exclude no-results/abandoned matches, super overs, overs outside those indices, and innings with an officially reduced quota (scheduled match quota or chase target below 20 overs). Also exclude first innings of `1136566`, `1136592`, and `1426298`; [E009](MATCHUP_METRICS.md) documents why the source needs these exceptions. Do not exclude an ordinary early chase or all-out innings. Apply the same eligibility to batter and league samples.
- Batter runs are off the bat. Balls faced exclude wides but include no-balls; legal bowling balls exclude both. Strike rate = `100 × batter runs / balls faced`. Batter dots are balls faced with zero runs off the bat; boundary rate counts off-the-bat fours/sixes on balls faced, excluding `non_boundary`. Both percentages divide by balls faced. Bowler-credited striker dismissals: bowled, caught, caught and bowled, LBW, stumped, hit wicket; a wide stumping can count without a ball faced. Run-outs and retirements do not count. A zero-ball sample can retain dismissals, but its rates and gaps are N/A. Count matches and seasons with positive balls faced.

## Benchmarks, shrinkage and trust

- A slice is batter × phase × known style. Pool league runs and balls in the same mapping mode, season, phase and style, including the target. Expected runs are the sum over valid seasons of batter balls × league runs per ball. Use the same benchmarked samples for actual runs, expected runs and balls. A valid league benchmark has positive balls and nonmissing runs (zero runs is valid). Personal context is the pooled other known type in the same phase and overlapping seasons with balls against both types; show its denominator or N/A, and never use it for flagging.
- Raw gap = `100 × (actual − expected) / benchmarked balls`. Shrunk gap = `raw gap × balls / (balls + 60)`. Flag at `≤ −10` using exact comparisons before display rounding. Use benchmarked positive-ball matches and valid benchmarks for trust counts. A qualifying season has at least 10 benchmarked balls; its raw gap must be strictly below zero to count as negative.
- Trust order: **Unavailable** if the gap cannot be computed; **Low** below any minimum (30 balls, 10 distinct matches, 2 seasons), diagnostic only; **No clear signal** if those minimums are met but the shrinkage flag is not set. For remaining flags, **High** requires at least 90 balls and 3 qualifying seasons, a negative gap in at least two thirds of qualifying seasons, and a 90% raw-gap interval strictly below zero; otherwise **Medium**. An unavailable interval cannot yield High. No clear signal does not imply strength.
- Bootstrap the raw gap using 2,000 draws, Python `Random(42)`, stable season/match-ID order and whole-match resampling with replacement **within season**, preserving the original number of matches, with single-match seasons fixed. Use all benchmarked seasons, not just qualifying seasons. Recompute pooled actual, expected and ball totals per draw with fixed season benchmarks. Use linearly interpolated fifth and 95th percentiles; return N/A if unavailable. This is conditional uncertainty, not a probability that a tactic works.

## Backtest and denominators

- Folds 2021–2024; expanding history begins in 2018 and ends before test season T. Build one common population of computable historical slices from pre-season-labelled training data only. Create candidates, flags and trust before reading test outcomes. A test slice is evaluable only with at least 12 balls and a valid pooled T benchmark; that benchmark is for scoring only. Persistence means a strictly negative raw T gap (zero is not persistent).
- Compare base rate (all evaluable historical candidates, no flags), raw gap ≤ −10, raw gap ≤ −10 with the 30-ball/10-match/2-season gate, and shrinkage flags (High+Medium main; High and Medium separately; Low diagnostic only). All methods use the same candidate universe and outcome definition. The reason for untestability is the first applicable of: missing test slice, fewer than 12 test balls, missing test benchmark.
- Flag coverage = flags / full historical candidate count, even within a trust group; N/A for base rate or zero candidates. Persistence = persistent / tested (tested flags, or evaluable candidates for base rate), not divided by all flags. Mean future gap is the arithmetic mean over tested candidate-season observations; pool observations, not per-season rates, for the overall rows. No tested observations means N/A. Report raw counts and missing reasons and retain the caveat that repeated batter observations are not independent. Do not equate different tested populations or imply causation. See [E011](DEVELOPMENT_BACKTEST.md).

## Audited development snapshot SHA-256

| Archive year | SHA-256 |
| --- | --- |
| 2018 | `b27bf64f613a6e39385bcb823323667737209864aa368cd5750f36f429980e74` |
| 2019 | `4ecf77a21d1fa36b37c13011ac2b5c3a1cf4731aa9bc4a53af14d048fd8436ba` |
| 2020 | `42ccbacb788bb82466cfbaa883d116f62440b145d5c8f2020db1b2cb4f59ed01` |
| 2021 | `84b5d7c9d6212b2af5f4b8861710ae826b69c89c3756d0a0612f34f3ea81b841` |
| 2022 | `1a3b94fc32d6ea4e13811b0846283e551699db6bbac550d4fe130be46c5ce2cb` |
| 2023 | `cf6c36f77af7ad687c4d452cd62c8c37597c45752a12055c9a66c4ef263044ad` |
| 2024 | `f3b8129074c629fd83388dca1e56a6020fdcc998e9ad074ecbc0dc4875310414` |

Archive URLs and provenance are in the [development data profile](DATA_PROFILE.md). Hold-out access requires a separately approved plan after freeze; the development build and application remain restricted to 2018–2024.
