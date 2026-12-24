# E010 trust ratings

E010 adds descriptive trust to one development matchup slice (batter, phase, pace or spin). It does not execute backtests or decide whether a tactic will succeed.

## Run one development slice

After building the [development database](../README.md#build-the-public-development-database), run from the repository root:

```powershell
.\.venv\Scripts\python.exe -B -m src.trust_rating a4cc73aa middle pace --first-season 2023 --last-season 2024
```

The [Python engine](../src/trust_rating.py) uses E009's read-only connection, which validates the pinned [public seed v1](../data/seeds/bowling_styles.v1.json) and does not read the private mapping. The [contribution query](../sql/trust_contributions.sql) joins whole-match totals to same-season pooled benchmarks for the chosen phase, style and mode.

The descriptive entry point uses retrospective styles. The separate historical entry point requires a development test season T (2019–2024), forces pre-season styles, and applies the upper bound T minus one to **both** match and league inputs. There is no retrospective override on that entry point. `--before-season` selects it and cannot be combined with `--last-season`. This produces a historical rating, not an evaluation against test-season outcomes.

## Sample, shrinkage and labels

Only matches with balls faced and valid season benchmarks contribute to trust counts, actual and expected runs, and uncertainty. A valid benchmark has a positive league ball count; zero league runs is a valid rate, not missing evidence. Report balls excluded for missing benchmarks. A qualifying season has **at least 10 benchmarked balls**. Its consistency result is negative only if its raw gap is strictly below zero.

Raw gap is **100 × (actual runs − expected runs) / benchmarked balls**. Expected runs use the corresponding fixed season benchmark per ball. Shrinkage moves small samples toward zero: **shrunk gap = raw gap × balls / (balls + 60)**. The flag is **shrunk gap ≤ −10**. Ratios, percentiles and decisions use exact fractions before conversion to JSON numbers; displayed rounding never determines a label. All ratings report balls, distinct matches, seasons, qualifying seasons, negative qualifying seasons, and reasons.

| Label | Rule, in order |
| --- | --- |
| Unavailable | No valid gap. Return N/A (JSON null) for the gaps, interval and flag; give the reason. |
| Low | Under 30 balls, under 10 distinct matches, or under 2 seasons. List each failed minimum. Any weakness flag is diagnostic only, not actionable. |
| No clear signal | Minimums met but shrunk gap does not cross the weakness threshold. This is not proof of batting strength. |
| High | Flagged, at least 90 balls and 3 qualifying seasons, at least two thirds of qualifying seasons below league, and the 90% raw-gap interval strictly below zero. |
| Medium | All other flagged samples that meet the minimums. List the unmet High criteria, including an unavailable interval. |

## What the interval means

A bootstrap checks how the gap varies when the observed matches are reselected. Sort by season and match ID; use Python's local random generator with seed **42** and **2,000** draws. In each draw, sample whole matches with replacement within each season, preserving that season's match count, not its ball count. A season with one match stays fixed. Use all benchmarked seasons, not just those qualifying for the High label. Pool the resampled actual and expected runs and balls to recompute the **raw**, not shrunk, gap. Use linear interpolation at the 5th and 95th percentiles for the 90% interval.

The interval treats the pooled league benchmarks as fixed, reflects only the observed match sample, and does not capture all uncertainty (e.g. changes in selection, opposition, or a single-match season). A narrow interval is not proof of a stable tactic; a missing interval cannot yield High. Personal context and wickets do not change these labels.

## Actual verification

The full suite returned **49 passed in 1.23 seconds** (`python -B -m pytest -q tests`). For Sanju Samson's 2023–2024 middle-overs pace slice, the CLI returned **131 balls, 22 matches, two qualifying seasons**, and **187 actual vs 191.46 expected**. The raw gap was **−3.40**, shrunk gap **−2.33**, and 90% raw-gap interval **[−28.44, +18.46]**. One of the two qualifying seasons was below its benchmark. The result was **No clear signal**, not a claim of strength.

## Independent hand check (no solution)

Two seasons have 15 benchmarked balls each across five distinct matches each. The batter scored 12 runs in the first season and 15 in the second. The league strike rates are 100 and 140 respectively. Calculate each season's expected runs, the pooled raw gap, the shrunk gap, the weakness flag, and the final label. You do not need to simulate an interval to decide this example.
