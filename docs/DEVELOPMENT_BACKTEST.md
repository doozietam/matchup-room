# E011 development backtest

## Run

Build the [development database](../README.md#build-the-public-development-database), then run from the repository root:

```powershell
.\.venv\Scripts\python.exe -B -m src.backtest
```

Add `--include-audit` for one record per historical candidate and test season. Output is JSON; the default includes only the summary. The engine uses the read-only E009 connection and pinned public bowling-style seed v1. It does not write to the database, use the private bundle, or load hold-out seasons.

For the Streamlit view, run `.\.venv\Scripts\python.exe -B -m src.backtest --output`. This writes the summary to the ignored `data/reports/development_backtest.json` and records fingerprints of the input database, public seed and analytics code. A rebuilt database or changed method can make the report stale; rerun the same command and reload the app. The app does not silently fall back to old results or regenerate the report on startup.

The report fingerprint includes the seed validator. The workspace separately tracks batter-summary SQL for caching. Reports with invalid types, missing or duplicate rows, inconsistent counts, rates or untestable reasons are rejected with the same rebuild command. These checks do not change the fold or outcome definitions.

## Method

- Test 2021, 2022, 2023 and 2024 in order, training on 2018 through the year before each test. For each fold, [training SQL](../sql/backtest_training.sql) reads positive-ball match contributions and valid pooled benchmarks from strictly earlier seasons. Use each season's own pre-season classifications in both training and testing, with no retrospective fallback.
- A candidate is one Cricsheet batter ID × phase × known bowling type with a computable training gap. A slice seen only in the test season cannot enter. Candidate selection and all flags and labels are completed before the [outcome query](../sql/backtest_outcomes.sql) reads that fold's test data.
- **Base rate:** score all evaluable candidates, regardless of flags. **Raw gap:** flag a training gap ≤ −10. **Sample-size-only:** same raw threshold plus at least 30 benchmarked balls, 10 distinct matches and two seasons. **Shrunk gap:** reuse [E010](TRUST_RATING.md) unchanged (k=60, −10 threshold and the same trust criteria). The main shrunk result is High and Medium together; report each separately and keep Low flags diagnostic only.
- Raw versus sample-size-only isolates the effect of the minimum sample requirements. Sample-size-only versus High+Medium shrunk uses the same minimums, so the change in the flag set comes from shrinkage, not an additional minimum or a High-only filter. Neither comparison is a causal estimate.
- An outcome is testable with **at least 12 balls faced** in the same test-season slice and a valid test-season benchmark. Persistence requires a **strictly negative** test-season raw gap versus that benchmark. A zero gap is testable but not persistent. Untestable reasons are mutually exclusive, in this order: no test slice, fewer than 12 balls, missing benchmark. A missing test slice can reflect no appearances, no eligible balls in the slice, or unavailable style coverage; the engine does not infer which. The test benchmark never influences training.

## How to read the report

- `candidate_count` is the complete historical cohort for that fold or overall. `group_candidate_count` is the count within the displayed trust group. **Flag coverage** is flags divided by the full candidate count even for trust-specific rows. Base-rate flags and coverage are N/A because no rule selects the base cohort.
- For flagged rules, tested + untestable = flags. **Persistence rate** is persistent divided by tested flags. For the base rate, tested counts evaluable candidates in the row, and its denominator is those candidates. Untestable observations are not counted as non-persistent; each row includes reason counts.
- **Mean future gap** is the arithmetic mean across tested slice-season observations in the row, not weighted by balls or split equally by year. Overall rates pool counts across the four folds. Undefined denominators return JSON null (N/A); a zero flag count on a nonempty cohort gives 0% coverage.
- The same batter can appear in multiple slices and test seasons, and training windows overlap. Observations are not independent. These are descriptive development comparisons, not evidence of a causal effect or tactical success. No persistence intervals or threshold tuning.

## Independent verification (no solution)

Suppose a rule flagged all three historical candidates. A has 12 test balls and a future gap of −5; B has 11 test balls; C has 12 test balls and a gap of exactly zero. Compute flag coverage, tested and untestable counts, persistent count and persistence rate. Which candidates belong in the mean future gap? Use the rules above before checking engine output on a small synthetic fixture.

## Verified development results

Run on the E009 development database with public seed v1. The full suite returned **58 passed in 2.21 seconds**. An independent audit aggregation reconciled **95 summary rows** with **3,983 unique candidate-season records**.

### Overall, pooled across test seasons

| Method | Candidates | Flags | Tested | Untestable | Persistent | Flag coverage | Persistence | Mean future gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base rate | 3983 | N/A | 1069 | 2914 | 574 | N/A | 53.70% | -1.80 |
| Raw gap | 3983 | 2303 | 370 | 1933 | 241 | 57.82% | 65.14% | -11.89 |
| Sample-size-only | 3983 | 360 | 169 | 191 | 111 | 9.04% | 65.68% | -14.51 |
| Shrunk High+Medium | 3983 | 261 | 129 | 132 | 85 | 6.55% | 65.89% | -16.68 |
| Shrunk High | 3983 | 77 | 49 | 28 | 31 | 1.93% | 63.27% | -15.88 |
| Shrunk Medium | 3983 | 184 | 80 | 104 | 54 | 4.62% | 67.50% | -17.16 |
| Shrunk Low (diagnostic) | 3983 | 594 | 74 | 520 | 52 | 14.91% | 70.27% | -14.16 |

### 2021

| Method | Candidates | Flags | Tested | Untestable | Persistent | Flag coverage | Persistence | Mean future gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base rate | 779 | N/A | 248 | 531 | 136 | N/A | 54.84% | -2.11 |
| Raw gap | 779 | 435 | 89 | 346 | 60 | 55.84% | 67.42% | -13.42 |
| Sample-size-only | 779 | 53 | 30 | 23 | 19 | 6.80% | 63.33% | -13.59 |
| Shrunk High+Medium | 779 | 37 | 20 | 17 | 11 | 4.75% | 55.00% | -13.58 |
| Shrunk High | 779 | 12 | 9 | 3 | 6 | 1.54% | 66.67% | -21.94 |
| Shrunk Medium | 779 | 25 | 11 | 14 | 5 | 3.21% | 45.45% | -6.75 |
| Shrunk Low (diagnostic) | 779 | 113 | 27 | 86 | 22 | 14.51% | 81.48% | -27.77 |

### 2022

| Method | Candidates | Flags | Tested | Untestable | Persistent | Flag coverage | Persistence | Mean future gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base rate | 888 | N/A | 268 | 620 | 139 | N/A | 51.87% | -0.27 |
| Raw gap | 888 | 522 | 107 | 415 | 61 | 58.78% | 57.01% | -3.11 |
| Sample-size-only | 888 | 80 | 52 | 28 | 28 | 9.01% | 53.85% | -5.56 |
| Shrunk High+Medium | 888 | 55 | 36 | 19 | 21 | 6.19% | 58.33% | -12.67 |
| Shrunk High | 888 | 19 | 15 | 4 | 6 | 2.14% | 40.00% | -6.09 |
| Shrunk Medium | 888 | 36 | 21 | 15 | 15 | 4.05% | 71.43% | -17.36 |
| Shrunk Low (diagnostic) | 888 | 129 | 19 | 110 | 12 | 14.53% | 63.16% | -5.18 |

### 2023

| Method | Candidates | Flags | Tested | Untestable | Persistent | Flag coverage | Persistence | Mean future gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base rate | 1071 | N/A | 269 | 802 | 144 | N/A | 53.53% | -1.07 |
| Raw gap | 1071 | 623 | 87 | 536 | 56 | 58.17% | 64.37% | -13.14 |
| Sample-size-only | 1071 | 100 | 40 | 60 | 26 | 9.34% | 65.00% | -15.04 |
| Shrunk High+Medium | 1071 | 72 | 30 | 42 | 19 | 6.72% | 63.33% | -16.17 |
| Shrunk High | 1071 | 19 | 9 | 10 | 5 | 1.77% | 55.56% | 1.10 |
| Shrunk Medium | 1071 | 53 | 21 | 32 | 14 | 4.95% | 66.67% | -23.57 |
| Shrunk Low (diagnostic) | 1071 | 160 | 14 | 146 | 10 | 14.94% | 71.43% | -6.07 |

### 2024

| Method | Candidates | Flags | Tested | Untestable | Persistent | Flag coverage | Persistence | Mean future gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base rate | 1245 | N/A | 284 | 961 | 155 | N/A | 54.58% | -3.69 |
| Raw gap | 1245 | 723 | 87 | 636 | 64 | 58.07% | 73.56% | -19.88 |
| Sample-size-only | 1245 | 127 | 47 | 80 | 38 | 10.20% | 80.85% | -24.54 |
| Shrunk High+Medium | 1245 | 97 | 43 | 54 | 34 | 7.79% | 79.07% | -21.83 |
| Shrunk High | 1245 | 27 | 16 | 11 | 14 | 2.17% | 87.50% | -31.20 |
| Shrunk Medium | 1245 | 70 | 27 | 43 | 20 | 5.62% | 74.07% | -16.27 |
| Shrunk Low (diagnostic) | 1245 | 192 | 14 | 178 | 8 | 15.42% | 57.14% | -8.18 |

### What the comparison shows

- The sample-size requirements removed **1,943** of the raw rule's flags (2,303 → 360). Persistence rose from **65.14%** to **65.68%** among tested flags. Testability rose from **370/2,303** to **169/360**. The large difference is how many slices were flagged, not a large change in persistence.
- With that same minimum sample filter, shrinkage removed **99** flags (360 → 261) and reduced coverage from **9.04%** to **6.55%**. Persistence was **65.89%** versus **65.68%** for sample-size-only, a **0.21 percentage-point** difference, with fewer tested (129 vs 169) and persistent flags (85 vs 111). The future gap among tested flags was more negative (−16.68 vs −14.51), but the persistence rate was higher than sample-size-only in just one fold (2022). This run does not establish a consistent shrinkage advantage.
- High persisted in **31/49** tested flags, versus **54/80** for Medium. Low diagnostic flags persisted in **52/74**, but **520 of 594** Low flags were untestable. These selected subsets do not validate the trust ranking or justify acting on Low flags.

| Overall cohort or method | No test slice | Fewer than 12 balls | Missing test benchmark |
| --- | ---: | ---: | ---: |
| Base rate | 2,192 | 722 | 0 |
| Raw gap | 1,504 | 429 | 0 |
| Sample-size-only | 123 | 68 | 0 |
| Shrunk High+Medium | 89 | 43 | 0 |
| Shrunk High | 18 | 10 | 0 |
| Shrunk Medium | 71 | 33 | 0 |
| Shrunk Low (diagnostic) | 387 | 133 | 0 |

Spot-check: For Samson's middle-overs pace slice in the 2024 fold, the standalone E010 historical rating matched the audit (401 balls, 59 matches, six seasons, raw +9.00, shrunk +7.82, no flag). The standalone E009 2024 pre-season-classified result matched the recorded test outcome (80 balls, raw +11.47, testable but not persistent). This spot-check is separate from the unanswered synthetic exercise.
