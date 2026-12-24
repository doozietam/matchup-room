# E009 matchup metrics and benchmarks

## Run the development example

Build the development database using the [README](../README.md#build-the-public-development-database), then from the repository root run:

```powershell
.\.venv\Scripts\python.exe -B -m src.matchup_metrics a4cc73aa --first-season 2023 --last-season 2024
```

The ID is Sanju Samson's Cricsheet ID. The engine checks the hash of the [committed public seed v1](../data/seeds/bowling_styles.v1.json) and installs session-local SQLite views. It opens the database read-only, ignores stored style tables (even if they contain the private mapping), and modifies no database files. The default mode is retrospective; `--mode preseason` uses only the bowler's season-specific seed row with a source date strictly before that season's first match date. Historical consumers must pass the last season **before** their test season. No backtest is executed here.

## What counts

- IPL development dates 2018–2024 only; calendar year from match date maps Cricsheet's 2020/21 label to 2020. Phases use zero-based overs **0–5 / 6–14 / 15–19**. Exclude no-results or abandoned matches, super overs, formally reduced innings (match quota or chase target below 20 overs), and any overs outside the standard phase range. A successful chase or all-out innings that ends early is not a reduced innings.
- Cricsheet lacks a first-innings target field for curtailments. The [2018 Match 6](https://www.iplt20.com/news/article/report-m06-rr-vs-dd), [2018 Match 32](https://www.iplt20.com/news/article/report-m32-dd-vs-rr), and [2024 Match 60](https://www.iplt20.com/news/article/tata-ipl-2024-match-60-kkr-vs-mi-match-report) score reports support the three E008 first-innings exceptions. The [2023 Final](https://www.iplt20.com/news/article/tata-ipl-2023-final-csk-vs-gt-match-report) illustrates the opposite: keep GT's full innings; exclude CSK's revised 15-over chase. Measured exclusions: **169** no-result deliveries, **80** super-over deliveries, **793** shortened-innings deliveries; **109,418** eligible of **110,460** recorded.
- Batter runs are off the bat. Balls faced exclude wides, but include no-balls; the latter still do not count as legal balls of the over. A batter dot has zero bat runs on a ball faced, even when extras are scored. A boundary is an off-the-bat four or six on a ball faced, excluding Cricsheet's `non_boundary` flag. Strike rate, batter dot %, and boundary % each use balls faced as the denominator. See the [New Zealand Cricket scorer's companion](https://www.nzc.nz/media/12873/scorer-companion-final-2016.pdf#page=6) and [Cricsheet format](https://cricsheet.org/format/json/).
- Credited dismissals are bowled, caught (including caught and bowled), LBW, stumped and hit wicket ([scorers' dismissal table](https://nswcusa.cricketnsw.com.au/app/uploads/2020/05/Scorers-Manual-030821-w-sheets.pdf#page=39)). Match the dismissed player to the striker; check whether a credited wicket exists instead of joining raw wickets to deliveries and multiplying rows. A stumping on a wide counts as a dismissal, not a ball faced. Run-outs, retirements, and other non-bowler dismissals receive no credit.
- A delivery with an Unknown style stays in eligible coverage and out of style-specific statistics. On public seed v1, retrospective mode has **932** Unknown delivery records; pre-season mode has **3,018**. Delivery records include wides; balls faced do not. The mapping describes customary bowler style, not the variation delivered on an individual ball.

## How the comparisons work

[Metric views](../sql/matchup_metrics.sql) preserve one row per eligible delivery per mapping mode, then sum per batter, match, phase and style, and again per season. Count matches and seasons only when there was at least one ball faced in the slice. A wicket-only sample can have a dismissal and zero balls, matches and seasons.

The [summary query](../sql/matchup_summary.sql) pools all classified batters' runs and balls in the same mode, season, phase and style, including the target batter. In each season, multiply that pooled runs-per-ball rate by the target batter's balls. Add these expected runs, then compare against actual runs on the same benchmarked balls: **raw gap = 100 × (actual minus expected) / benchmarked balls**. Missing benchmarks are not set to zero; the summary reports balls omitted. The personal comparison pools the target batter's actual runs and balls against the other known type, in the same phase and only seasons with balls faced against both types. It reports the comparator's balls and seasons. A missing comparison or zero denominator is **N/A** (SQL `NULL`, JSON `null`); a slice with no classified records has no row.

## Verified development example

- [2024 RR–LSG Match 4](https://www.iplt20.com/news/article/tata-ipl-2024-match-04-rr-vs-lsg-match-report): Samson's 82 off 52 reconciles across phases. Without the runless no-ball it would be 51 balls. The independent raw JSON tally for his middle-overs pace slice gives **9 delivery records, 8 balls, 20 runs, 2 batter dots, 3 boundaries and no credited dismissal**; the SQL agrees. The [2024 KKR–SRH Match 3 report](https://www.iplt20.com/news/article/tata-ipl-2024-match-03-kkr-vs-srh-match-report) also agrees with no-ball counts for Russell (64 off 25, not 24) and Ramandeep (35 off 17, not 16), both with runs off those no-balls.
- [2024 Eliminator](https://www.iplt20.com/news/article/tata-ipl-2024-eliminator-rcb-vs-rr-match-report): Samson's wide stumping by Karn Sharma is one credited dismissal and zero balls faced. Anuj Rawat's run-out in the [2024 opener](https://www.iplt20.com/news/article/tata-ipl-2024-match-01-csk-vs-rcb-match-report) is not bowler-credited.
- For Samson's 2023–2024 middle-overs pace slice, independently recomputing from the two seasons' target sample sizes and pooled counts gives **191.46 expected runs**, versus **187 actual off 131 balls** (raw gap **−3.40**). His same-phase personal spin comparison is **335 off 217 balls** across both seasons. These are descriptive results, not a trust rating.

## Independent SQL exercise (no solution)

Open a Python REPL from the project root and create a SQL connection with `from src.matchup_metrics import connect_metrics; db = connect_metrics("data/development.sqlite")`. Use `db.execute(your_sql)` for your queries. For Andre Russell (`bbd41817`) in 2024 KKR–SRH Match 3 (`1422121`), filter `matchup_deliveries` to retrospective, death overs and pace. Count rows, then sum runs, balls faced, batter dots, boundaries and dismissals. Look at any no-ball before calculating strike rate and dot percentage. Compare with `matchup_match` only after writing your tally. The match report is a check on the whole innings, not the phase/style split.
