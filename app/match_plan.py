"""Offline, escaped A4 HTML for the planning handoff."""

from html import escape

from app.branding import BRAND_CSS, brand
from app.briefing import briefing, interval_assessment
from app.data import PHASES


def direct_summary(rows, batter_count):
    # Reserve the full page for the existing evidence on dense shortlists.
    shown = rows[:2] if batter_count <= 5 else []
    parts = []
    for row in shown:
        parts.append(f'<small><b>{escape(row["Matchup"])} · {escape(row["Phase"])}</b>: '
                     f'{row["Runs"]} runs / {row["Balls faced"]} balls; {row["Credited dismissals"]} dismissals; '
                     f'{row["Matches with balls faced"]} matches, {row["Seasons with balls faced"]} seasons '
                     'with balls faced.</small>')
    if not rows:
        return ""
    return ("<p><b>Direct encounters · descriptive only</b></p>" + "".join(parts)
            + f"<small>Saved pair-phase rows shown: {len(shown)} of {len(rows)}; omitted: "
              f"{len(rows) - len(shown)}. All teams in the selected period. Full detail on screen.</small>")


def render_match_plan(opposition, selections, matchup_results, *, cutoff, seasons, direct_rows=()):
    """Use at most one supported/cautionary candidate per selected batter."""
    rows = []
    findings, counts = briefing(selections, matchup_results)
    for name, row, category, slice_counts in findings:
        evidence = ""
        if row is not None:
            trust = row["trust"]
            label = f'{trust["label"]} trust'
            detail = f'{PHASES[row["phase"]]} / {row["style"].title()}'
            rates = (f'Batter SR {row["strike_rate"]:.1f}; league SR {row["benchmark_strike_rate"]:.1f}; '
                     f'shrunk gap {trust["shrunk_gap"]:+.1f}')
            assessment, interval = interval_assessment(trust)
            season_count = f'{trust["negative_qualifying_seasons"]} of {trust["qualifying_seasons"]}'
            evidence = brief_fields([("Benchmarked balls", trust["balls"]), ("Distinct matches", trust["matches"]),
                                     ("Qualifying seasons below league", season_count)])
            interval_text = f"{assessment} ({interval})" if interval else assessment
            interval_line = brief_fields([("90% raw-gap interval", interval_text)])
            reason = trust["reasons"][1] if trust["label"] == "Medium" and len(trust["reasons"]) > 1 else ""
            evidence += interval_line + (f"<small>{escape(reason)}</small>" if reason else "")
            level = trust["label"].lower()
        else:
            label, detail, rates = category, "No priority candidate", ""
            level = "neutral" if category == "No clear signal" else "limited"
        rate_line = f"<span class='rates'>{escape(rates)}</span>" if rates else ""
        evidence += brief_fields(slice_counts.items())
        rows.append(f"<tr><th scope='row'>{escape(name)}<span class='trust {level}'>{escape(label)}</span></th>"
                    f"<td><b>{escape(detail)}</b>{rate_line}{evidence}</td></tr>")
    omitted = sum(slice_counts["Other review candidates omitted"] for *_, slice_counts in findings)
    omission = f" Additional review candidates omitted: {omitted}." if omitted else ""
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Match plan · {escape(opposition)}</title>
<style>
{BRAND_CSS}
@page {{size:A4; margin:10mm}}
* {{box-sizing:border-box}}
body {{max-width:190mm; margin:0 auto; padding:7mm; color:#14273c; background:#fff;
       font:10pt/1.26 system-ui, sans-serif; overflow-wrap:anywhere}}
header {{border-bottom:1pt solid #a7bcb6; padding:0 0 6pt}}
.mr-brand {{font-size:13pt; background:#14273c; color:#fff; border-radius:3pt; padding:4pt 6pt;}}
h1 {{margin:3pt 0; font-size:24pt; line-height:1.12}}
.summary {{display:flex; flex-wrap:wrap; gap:3pt 12pt; padding:5pt 7pt; margin:5pt 0;
           background:#edf3f0; border:1px solid #bdcbc5; border-radius:3pt; font-size:9pt}}
.summary b {{font-variant-numeric:tabular-nums}}
p {{margin:5pt 0}} table {{border-collapse:collapse; width:100%; margin:9pt 0}}
tr {{break-inside:avoid}} th, td {{text-align:left; vertical-align:top; padding:4pt;
                                    border-bottom:0.5pt solid #b8c8c4}}
thead {{color:#14273c; background:#edf3f0}} tbody th {{width:25%}}
.trust {{display:table; margin-top:1pt; padding:0 3pt; font-size:8.5pt; border:1px solid #aab5b0;
         border-radius:2pt; color:#14273c}}
.high {{background:#daeee4; border-color:#608977}} .medium {{background:#ffeecf; border-color:#aa8650}}
.neutral {{background:#e8eff6}} .limited {{background:#eef0f2}}
small {{display:block; font-size:8.5pt; line-height:1.19}}
.rates {{display:block; font-size:8.5pt; line-height:1.19}}
.brief-fields {{display:flex; flex-wrap:wrap; column-gap:7pt; row-gap:0; margin:0;
                font-size:8.5pt; line-height:1.16}}
.brief-fields div {{display:inline-flex; gap:3pt; align-items:baseline}}
.brief-fields dt {{color:#344e60}} .brief-fields dd {{margin:0; font-weight:700}}
footer {{font-size:8.5pt; color:#344e60}}
a {{color:#0a5740}}
@media print {{
    body {{margin:0; padding:0; line-height:1.16}}
    header {{padding:0 0 3pt}}
    .mr-brand {{font-size:11pt; border:1pt solid #14273c; color:#14273c; background:#fff}}
    h1 {{font-size:22pt}}
    table, p {{margin:4pt 0}}
    th, td {{padding:1.5pt 4pt}}
    small {{line-height:1.13}}
    .rates {{display:inline; margin-left:5pt}}
}}
</style>
<main><header>{brand()}<h1>{escape(opposition)} · Opposition brief</h1>
<p>Historical seasons: {seasons[0]}–{seasons[1]}. Data cutoff: {escape(cutoff)}.</p></header>
<div class="summary"><span><b>{len(selections)}</b> selected</span><span><b>{counts['High']}</b> High priority</span>
<span><b>{counts['Medium']}</b> Medium priority</span><span><b>{counts['None']}</b> without priority</span></div>
<p>Historical shortlist, not a confirmed lineup. One priority per batter; High and Medium are for review, not proven weaknesses.</p>
<table><thead><tr><th scope="col">Batter and trust</th><th scope="col">Priority matchup, why it qualifies and other slices</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
{direct_summary(direct_rows, len(selections))}
<footer><p>See Batter Analysis for all six slices per batter.{escape(omission)} No clear signal is not proof of strength.</p>
<p>SR = runs per 100 balls. Bowling-type findings exclude Unknown; direct encounters do not. Intervals use fixed league benchmarks.
2025–2026 reserved for independent validation. High did not outperform Medium in the development backtest.</p>
<p>Data: <a href="https://cricsheet.org/">Cricsheet</a> (ODC-BY 1.0).
Bowling styles: public seed v1, dated Wikipedia revisions (CC BY-SA 4.0 where applicable).</p></footer>
</main></html>
"""


def brief_fields(items):
    fields = "".join(f"<div><dt>{escape(label)}:</dt><dd>{escape(str(value))}</dd></div>"
                     for label, value in items)
    return f"<dl class='brief-fields'>{fields}</dl>"
