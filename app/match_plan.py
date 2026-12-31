"""Offline, escaped A4 HTML for the planning handoff."""

from html import escape
from datetime import date
from pathlib import Path

from app.briefing import briefing, interval_assessment
from app.data import PHASES


def direct_summary(rows, batter_count):
    # Keep the existing compact direct-evidence section visible in both layouts.
    shown = rows[:2] if batter_count <= 5 else rows[:1]
    parts = []
    for row in shown:
        parts.append(f'<p class="direct-row"><b>{escape(row["Matchup"])} · {escape(row["Phase"])}</b>: '
                     f'{row["Runs"]} runs / {row["Balls faced"]} balls; {row["Credited dismissals"]} dismissals; '
                     f'{row["Matches with balls faced"]} matches, {row["Seasons with balls faced"]} seasons '
                     'with balls faced.</p>')
    if not rows:
        return ""
    return ("<h2>Direct encounters · descriptive only</h2>" + "".join(parts)
            + f"<small class='direct-summary-note'>Saved pair-phase rows shown: {len(shown)} of {len(rows)}; omitted: "
              f"{len(rows) - len(shown)}. All teams in the selected period. Full detail on screen.</small>")


def render_match_plan(opposition, selections, matchup_results, *, cutoff, seasons, direct_rows=()):
    """Use at most one supported/cautionary candidate per selected batter."""
    priorities = []
    others = []
    findings, counts = briefing(selections, matchup_results)
    for name, row, category, slice_counts in findings:
        if row is not None:
            trust = row["trust"]
            label = f'{trust["label"]} trust'
            detail = f'{PHASES[row["phase"]]} · {row["style"].title()}'
            assessment, interval = interval_assessment(trust)
            season_count = f'{trust["negative_qualifying_seasons"]} of {trust["qualifying_seasons"]}'
            interval_text = f"{assessment} ({interval})" if interval else assessment
            reason = trust["reasons"][1] if trust["label"] == "Medium" and len(trust["reasons"]) > 1 else ""
            reason_html = f"<p class='trust-reason'>{escape(reason)}</p>" if reason else ""
            level = trust["label"].lower()
            priorities.append(
                f"<article class='priority-card {level}'><div class='priority-head'><h3>{escape(name)}</h3>"
                f"<span class='trust {level}'>{label}</span></div><p class='phase'>{escape(detail)}</p>"
                f"<div class='metric-row'><div><span>Batter SR</span><b>{row['strike_rate']:.1f}</b></div>"
                f"<div><span>League SR</span><b>{row['benchmark_strike_rate']:.1f}</b></div>"
                f"<div><span>Shrunk gap</span><b>{trust['shrunk_gap']:+.1f}</b></div></div>"
                f"<p class='evidence'><b>Evidence:</b> {trust['balls']} benchmarked balls · {trust['matches']} distinct matches · "
                f"{season_count} qualifying seasons below league</p>"
                f"<p class='interval'><b>90% raw-gap interval:</b> {escape(interval_text)}</p>"
                f"{reason_html}"
                f"<p class='other-slices'>Other slices: "
                f"{slice_counts['No clear signal']} no clear signal · {slice_counts['Insufficient evidence']} insufficient evidence · "
                f"{slice_counts['Other review candidates omitted']} additional review candidates omitted.</p></article>"
            )
        else:
            level = "neutral" if category == "No clear signal" else "limited"
            cells = "".join(f"<td class='num'>{slice_counts[key]}</td>" for key in
                            ("No clear signal", "Insufficient evidence", "Other review candidates omitted"))
            others.append(f"<tr><th scope='row'>{escape(name)} <small>· {escape(category)}</small></th>{cells}</tr>")
    priority_section = ("<h2>Priority matchups</h2><section class='priority-list'>" + "".join(priorities)
                        + "</section>") if priorities else ""
    other_table = ("<h2>Batters without a priority finding</h2><table><thead><tr><th>Batter and assessment</th>"
                   "<th class='num'>No clear signal</th><th class='num'>Insufficient evidence</th>"
                   "<th class='num'>Other review candidates omitted</th></tr></thead><tbody>"
                   + "".join(others) + "</tbody></table>") if others else ""
    omitted = sum(slice_counts["Other review candidates omitted"] for *_, slice_counts in findings)
    omission = f" Additional review candidates omitted: {omitted}." if omitted else ""
    try:
        cutoff_display = date.fromisoformat(cutoff).strftime("%d %B %Y").lstrip("0")
    except (TypeError, ValueError):
        cutoff_display = str(cutoff)
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Match plan · {escape(opposition)}</title>
<style>
{Path(__file__).with_name("print_brief.css").read_text(encoding="utf-8")}
</style>
<main class="{'dense' if len(selections) > 5 else 'standard'}"><header><p class="eyebrow">MATCHUP ROOM · OPPOSITION BRIEF</p>
<h1>{escape(opposition)}</h1><p class="date-line">IPL {seasons[0]}–{seasons[1]} · Data cutoff: {escape(cutoff_display)}</p></header>
<div class="summary"><div><b>{len(selections)}</b><span>Selected</span></div><div class="high-count"><b>{counts['High']}</b><span>High priority</span></div>
<div class="medium-count"><b>{counts['Medium']}</b><span>Medium priority</span></div><div><b>{counts['None']}</b><span>Without priority</span></div></div>
<p>Historical shortlist, not a confirmed lineup. One priority per batter; High and Medium are for review, not proven weaknesses.</p>
{priority_section}
{other_table}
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
