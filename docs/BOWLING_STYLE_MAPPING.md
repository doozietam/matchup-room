# E008 bowling-style mapping

## Rebuild locally

After building the **2018–2024 development** database, run:

```powershell
.\.venv\Scripts\python.exe -B -m src.map_bowling_styles
```

The loader reads the local, Git-ignored reviewed bundle at `data/restricted/e008/bowling_mapping.json`. Build the bundle from the saved E008 historical captures and review using the local `node data/restricted/e008/prepare_mapping.cjs` helper (writes a new bundle only; does not overwrite an existing one). Both commands need no network or new packages. A clean public clone does not include the bundle or raw evidence; a public data-release path remains open. Neither command changes delivery rows or the ingest schema used for a single match.

## Method and provenance

- `bowling_styles_retrospective` has one record per Cricsheet bowler ID. It uses development-era evidence through 2024; never use it for earlier backtest decisions.
- `bowling_styles_preseason` has exactly one record per bowler and development calendar season with a delivery, including Unknowns. The cutoff is midnight UTC on the season's first match date. A source dated that day or later is rejected. Each selection uses its own cutoff snapshot or a dated manual source already available then. No forward information fills early blanks. For a backtest, restrict historical inputs to seasons before the test season and use the dated table, not the retrospective label.
- The primary label is usual **pace**, **spin**, or **unknown**, not a tag for the actual delivery. Optional arm and subtype are not analytical groupings. Missing or conflicting optional detail is withheld where the audit does not support it. In particular keep Raghav Goyal's subtype unset; note Vivrant Sharma's arm discrepancy and the dated evidence supporting right-arm leg spin. Malinga's domestic spin exception and Shashank Singh's mixed revision do not override dated evidence of their usual IPL pace. Warner remains Unknown because the mixed evidence does not establish a single usual style for those deliveries.
- Each supported row records the publication/revision date and source URL; Unknown rows keep a reason and a dated citation where available. The original revision checks were performed on 20 December 2026 and the manual source checks on 23 December 2026. Additional corroboration and conflicting citations are in the unchanged private audit captures, provenance notes and validation report; a URL is attribution, not a licence grant.
- Keep comparisons labelled **classified bowlers only**. Counts are delivery records, including wides. Eligible rows exclude no-results, super overs and officially reduced innings, including the three first-innings exceptions identified in the audit. The loader uses a LEFT JOIN and unique mapping keys to preserve unmatched and Unknown deliveries. Use of these labels alone does not freeze the benchmark or authorize hold-out analysis.

## Attribution and release status

[Cricsheet](https://cricsheet.org/register/#license) supplied the player registry crosswalk under the [Open Data Commons Attribution License](https://opendatacommons.org/licenses/by/1-0/). [Wikidata structured data](https://www.wikidata.org/wiki/Wikidata:Licensing) is CC0; retain links to the [MediaWiki historical revisions](https://www.mediawiki.org/wiki/API:Revisions), and follow [Wikimedia terms](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use/en#7._Licensing_of_Content) for any covered content. The [IPL terms](https://www.iplt20.com/terms-and-conditions) and [ESPN terms pointer](https://support.espn.com/hc/en-us/articles/360035445091-Terms-of-Use) do not establish a redistribution grant for profile or source tables. The derived bundle contains normalized labels, IDs, dates, links and audit notes, not profile prose or tables. Keep it and the complete workbook Git-ignored: publication of a derived bundle has not been cleared. No additional source research was performed during implementation.

## Measured delivery coverage

| Season | Raw | Eligible | Retrospective eligible | Pre-season eligible |
| --- | ---: | ---: | ---: | ---: |
| 2018 | 14,286 | 13,887 | 13,887 | 13,601 |
| 2019 | 14,312 | 14,242 | 14,242 | 14,147 |
| 2020 | 14,559 | 14,510 | 14,508 | 14,052 |
| 2021 | 14,425 | 14,413 | 14,413 | 14,254 |
| 2022 | 17,912 | 17,912 | 17,912 | 17,317 |
| 2023 | 17,863 | 17,552 | 17,552 | 17,057 |
| 2024 | 17,103 | 16,902 | 16,902 | 16,902 |
| Overall | 110,460 | 109,418 | 109,416 | 107,330 |

Raw retrospective coverage: 110,458 of 110,460. Retrospective eligible coverage: 99.9982%; pre-season eligible coverage: 98.09%. There are 282 retrospective records (281 classified) and 805 player-season records.

## SQL verification exercise

Write a query against `bowling_styles_preseason` for player ID `dcce6f09`. Select the season, label, cutoff date, source date and note. What tells you the source was available before the cutoff? Then try joining the 2020 delivery records on bowler ID and season: count all the rows, including the wide. Check against two delivery records and an Unknown label.
