"""Matchup Room's local, development-only Streamlit workspace."""

from collections import Counter
from hashlib import sha256
from html import escape
from math import ceil
import os
from pathlib import Path
import sqlite3
import sys

import streamlit as st

# A file-based Streamlit launch can start with only app/ on the import path.
PROJECT_ROOT = str(Path(__file__).resolve().parents[1])
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.branding import BRAND_CSS, brand
from app.briefing import briefing, interval_assessment
from app.data import (
    HEAD_TO_HEAD_SQL, PHASES, STYLES, batter_matchups, head_to_head, load_bowling_setup,
    load_coverage, load_setup, read_backtest, workspace_cache_identity,
)
from app.match_plan import render_match_plan
from app.presentation import bar_chart, labelled_fields, metric_cards, trust_badge
from src.backtest import REPORT_PATH, report_identity
from src.release_bundle import CACHE, install_bundle
from src.matchup_metrics import ROOT


VIEWS = ("Match Setup", "Batter Analysis", "Head-to-Head", "Match Plan", "Backtest Results", "Method & Data")
BUILD = "python -m src.ingest_development"
REBUILD = "python -m src.backtest --output"
DEVELOPMENT = "IPL 2018–2024 development data · Public seed v1 · 2025–2026 hold-out evaluation pending."
REVIEW = "High and Medium are candidates for tactical review, not guaranteed weaknesses or proven tactics."
BACKTEST_LIMIT = "High did not outperform Medium in the verified E011 development backtest."
PAIR_HISTORY = ("Teams suggest players, not filters: this includes eligible IPL encounters in the selected seasons "
                "for these player IDs, including previous teams.")


@st.cache_data(show_spinner=False, max_entries=8)
def cached_setup(database, identity):
    return load_setup(database)


@st.cache_data(show_spinner=False, max_entries=128)
def cached_matchups(database, identity, batter, seasons):
    return batter_matchups(database, batter, *seasons)


@st.cache_data(show_spinner=False, max_entries=8)
def cached_coverage(database, identity):
    return load_coverage(database)


@st.cache_data(show_spinner=False, max_entries=8)
def cached_bowling_setup(database, identity):
    return load_bowling_setup(database)


@st.cache_data(show_spinner=False, max_entries=128)
def cached_pair(database, identity, sql_hash, batter, bowler, seasons):
    return head_to_head(database, batter, bowler, *seasons)


def pair_rows(database, identity, batter, bowler):
    sql_hash = sha256(HEAD_TO_HEAD_SQL.read_bytes()).hexdigest()
    return cached_pair(database, identity, sql_hash, batter, bowler, st.session_state["seasons"])


def number(value, places=0, *, signed=False):
    if value is None:
        return "N/A"
    return format(value, f"{'+' if signed else ''},.{places}f")


def percent(value):
    return "N/A" if value is None else f"{100 * value:.2f}%"


def reset_batters(suggestions):
    st.session_state["batters"] = list(suggestions.get(st.session_state["opposition"], {}).get("batters", []))
    if st.session_state.get("bowling_team") == st.session_state["opposition"]:
        st.session_state["bowling_team"] = None
        st.session_state["bowlers"] = []
    clear_pair_evidence()


def clear_pair_evidence():
    st.session_state.pop("plan_pair", None)


def reset_bowlers():
    st.session_state.pop("bowlers", None)
    clear_pair_evidence()


def batter_labeler(names):
    counts = Counter(names.values())

    def label(player_id):
        name = names[player_id]
        return name if counts[name] == 1 else f"{name} · {player_id}"

    return label


def setup_view(database, identity, names, suggestions, cutoff, *, compact=False):
    if not compact:
        st.header("Match Setup")
    with st.container(border=not compact):
        st.selectbox("Opposition", list(suggestions), key="opposition",
                     on_change=reset_batters, args=(suggestions,))
        team = st.session_state["opposition"]
        st.caption(f"Suggested from {suggestions[team]['season']} batting appearances for {team}. "
                   "This is a historical shortlist, not a confirmed current squad.")
    with st.container(border=not compact):
        st.multiselect("Selected batters", sorted(names, key=lambda key: (names[key], key)),
                       key="batters", format_func=batter_labeler(names), max_selections=11,
                       on_change=clear_pair_evidence)
    bowler_names = {}
    with st.container(border=not compact):
        bowling_team = st.selectbox("Own bowling team", [name for name in suggestions if name != team],
                                    index=None, key="bowling_team",
                                    on_change=reset_bowlers)
        if bowling_team:
            bowler_names, bowling_suggestions = cached_bowling_setup(database, identity)
            suggested = bowling_suggestions.get(bowling_team)
            if "bowlers" not in st.session_state:
                st.session_state["bowlers"] = list(suggested["bowlers"]) if suggested else []
            if suggested:
                st.caption(f"Suggested from {suggested['season']} bowling appearances for {bowling_team}. "
                           "This is a historical shortlist, not a confirmed current squad.")
            else:
                st.caption("No recorded bowling suggestions for this team. Edit the historical shortlist manually.")
            st.multiselect("Selected bowlers", sorted(bowler_names, key=lambda key: (bowler_names[key], key)),
                           key="bowlers", format_func=batter_labeler(bowler_names), max_selections=11,
                           on_change=clear_pair_evidence)
    with st.container(border=not compact):
        st.slider("Analysis seasons", 2018, 2024, key="seasons", on_change=clear_pair_evidence)
        st.caption("Includes each batter's full eligible IPL history in these seasons, not just matches for or against the opposition.")
    if not compact:
        first, last = st.session_state["seasons"]
        metric_cards([("Selected batters", len(st.session_state["batters"]), "Editable shortlist"),
                      ("Analysis seasons", f"{first}–{last}", "Inclusive"), ("Data cutoff", cutoff, "Development data")])
    return bowler_names


def selected_matchups(database, identity, names):
    batters = [(key, names[key]) for key in st.session_state["batters"]]
    if not batters:
        st.info("Select at least one batter in Match Setup.")
        return [], {}
    with st.spinner("Loading matchup evidence…"):
        return batters, {
            key: cached_matchups(database, identity, key, st.session_state["seasons"])
            for key, _ in batters
        }


def show_matchup_details(row):
    trust = row["trust"]
    sample = st.columns(3)
    sample[0].metric("Strike rate", number(row["strike_rate"], 2), border=True)
    sample[1].metric("League benchmark", number(row["benchmark_strike_rate"], 2), border=True)
    sample[2].metric("Shrunk gap", number(trust["shrunk_gap"], 2, signed=True), border=True)
    st.caption("A negative gap means the batter scored below the relevant league benchmark.")
    if row["strike_rate"] is not None and row["benchmark_strike_rate"] is not None:
        batter, league = row["strike_rate"], row["benchmark_strike_rate"]
        maximum = max(50, ceil(max(batter, league) / 50) * 50)
        bar_chart("Strike rate versus league benchmark",
                  [("Batter", batter, number(batter, 2), "", "#15634D"),
                   ("League benchmark", league, number(league, 2), "", "#223D56")],
                  maximum=maximum, axis="Runs per 100 balls",
                  ticks=["0", number(maximum / 2), number(maximum)])
        st.caption("Batter strike rate uses all eligible balls in this slice. The league benchmark and "
                   "gaps use only seasons with valid benchmarks; see the counts below.")
    with st.container(border=True):
        st.markdown("**Trust assessment**")
        st.html(trust_badge(trust["label"]))
        for reason in trust["reasons"]:
            st.write(reason)
    metric_cards([("Benchmarked balls", number(trust["balls"]), "Sample used for trust"),
                  ("Distinct matches", number(trust["matches"]), "With benchmarked balls"),
                  ("Seasonal consistency", f'{trust["negative_qualifying_seasons"]} of {trust["qualifying_seasons"]}',
                   "Qualifying seasons below league")])
    interval = trust["interval"]
    interval_text = "N/A" if interval is None else " to ".join(number(end, 2, signed=True) for end in interval)
    metrics = [
        ("Raw gap", number(trust["raw_gap"], 2, signed=True)),
        ("90% raw-gap interval", interval_text),
        ("Runs / balls faced", f"{number(row['runs'])} / {number(row['balls'])}"),
        ("Distinct matches / seasons", f"{number(row['matches'])} / {number(row['seasons'])}"),
        ("Benchmarked balls / matches", f"{number(trust['balls'])} / {number(trust['matches'])}"),
        ("Qualifying seasons / below league",
         f"{number(trust['qualifying_seasons'])} / {number(trust['negative_qualifying_seasons'])}"),
        ("Balls without a benchmark", number(row["balls_without_benchmark"])),
        ("Batter dots / boundaries", f"{number(row['batter_dot_pct'], 1)}% / {number(row['boundary_pct'], 1)}%"
         if row["balls"] else "N/A"),
        ("Bowler-credited dismissals", number(row["dismissals"])),
        ("Personal SR (other style)", number(row["personal_strike_rate"], 2)),
        ("Personal comparator balls / seasons",
         f"{number(row['personal_balls'])} / {number(row['personal_seasons'])}"),
    ]
    st.markdown("**Detailed statistics**")
    st.table([{"Metric": metric, "Value": value} for metric, value in metrics])
    if trust["interval_reason"]:
        st.caption(trust["interval_reason"])
    st.caption("The interval resamples whole matches with fixed league benchmarks; it is not "
               "a probability of tactical success. Personal context is not a trust rule.")


def matchup_grid(batters, indexed, cells):
    columns = "".join(f'<th scope="col">{PHASES[phase]} <small>{style.title()}</small></th>'
                      for phase, style in cells)
    rows = []
    for batter_id, name in batters:
        values = []
        for matchup in cells:
            row = indexed[batter_id].get(matchup)
            if row is None:
                gap, sample, trust = "N/A", "No classified deliveries", "Unavailable"
            else:
                gap = number(row["trust"]["shrunk_gap"], 2, signed=True)
                sample = f'{number(row["balls"])} balls faced'
                trust = row["trust"]["label"]
            values.append(f'<td><strong class="mr-cell-gap">{gap}</strong>'
                          f'<span class="mr-cell-sample">{sample}</span>{trust_badge(trust)}</td>')
        rows.append(f'<tr><th scope="row">{escape(name)}</th>{"".join(values)}</tr>')
    st.html('<div class="mr-grid" role="region" aria-label="Matchup grid, scroll for all columns" tabindex="0">'
            '<table aria-label="Shrunk strike-rate gap, balls faced and trust by batter, phase and bowling type">'
            f'<thead><tr><th scope="col">Batter</th>{columns}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def analysis_view(database, identity, names):
    st.header("Batter Analysis")
    first, last = st.session_state["seasons"]
    st.caption(f"Retrospective · {first}–{last} · Classified bowlers only. "
               "Grid cells show the shrunk strike-rate gap, balls faced and trust rating.")
    batters, results = selected_matchups(database, identity, names)
    if not batters:
        return
    st.info(REVIEW)
    st.subheader("Phase and bowling-type grid")
    cells = [(phase, style) for phase in PHASES for style in STYLES]
    indexed = {key: {(row["phase"], row["style"]): row for row in results[key]} for key, _ in batters}
    phase_filter = st.selectbox("Grid phase", ["All six matchups", *PHASES.values()])
    st.caption("Scroll across the full grid or select a phase to see just its pace and spin columns.")
    grid_cells = [(phase, style) for phase, style in cells
                  if phase_filter in {"All six matchups", PHASES[phase]}]
    matchup_grid(batters, indexed, grid_cells)

    compare_left, compare_right = st.columns(2)
    batter = compare_left.selectbox("Batter to inspect", list(indexed), format_func=batter_labeler(names))
    phase, style = compare_right.selectbox("Matchup to inspect", cells,
                                          format_func=lambda key: f"{PHASES[key[0]]} / {key[1].title()}")
    st.subheader(f"{names[batter]} · {PHASES[phase]} / {style.title()}")
    row = indexed[batter].get((phase, style))
    if row is None:
        st.info("N/A — no classified delivery records for this batter, phase, and style.")
    else:
        show_matchup_details(row)


def head_to_head_view(database, identity, names, bowler_names):
    st.header("Head-to-Head")
    st.caption(PAIR_HISTORY)
    st.caption("Descriptive history only. Small samples do not establish a weakness or predict a future result.")
    batters = st.session_state["batters"]
    bowlers = st.session_state.get("bowlers", []) if bowler_names else []
    if not batters or not bowlers:
        st.info("Choose two historical teams and add batters and bowlers in Match Setup.")
        return

    saved = st.session_state.get("plan_pair")
    default_batter = batters.index(saved[0]) if saved and saved[0] in batters else 0
    left, right = st.columns(2)
    batter = left.selectbox("Head-to-head batter", batters, index=default_batter, key="pair_batter",
                            format_func=batter_labeler(names), on_change=clear_pair_evidence)
    opponents = [bowler for bowler in bowlers if bowler != batter]
    if not opponents:
        st.info("Choose a different bowler; a player cannot face themselves.")
        return
    default_bowler = opponents.index(saved[1]) if saved and saved[1] in opponents else 0
    bowler = right.selectbox("Head-to-head bowler", opponents, index=default_bowler, key="pair_bowler",
                             format_func=batter_labeler(bowler_names), on_change=clear_pair_evidence)
    first, last = st.session_state["seasons"]
    st.caption(f"{first}–{last} · Bowler style is not required for a direct matchup.")
    rows = pair_rows(database, identity, batter, bowler)
    table = []
    for phase, label in PHASES.items():
        row = rows.get(phase, {})
        status = ("No eligible encounters" if not row else
                  "Recorded deliveries; zero balls faced" if not row["balls"] else "Balls faced")
        table.append({
            "Phase": label, "Runs": number(row.get("runs")), "Balls faced": number(row.get("balls")),
            "Strike rate": number(row.get("strike_rate"), 2), "Credited dismissals": number(row.get("dismissals")),
            "Batter dot %": number(row.get("dot_pct"), 2), "Boundary %": number(row.get("boundary_pct"), 2),
            "Matches with balls faced": number(row.get("matches", 0)),
            "Seasons with balls faced": number(row.get("seasons", 0)), "Evidence": status,
        })
    st.table(table)
    st.caption("Match and season counts require positive balls faced. At zero balls, rates are N/A, "
               "but a credited dismissal can still count. Scroll the table for all columns.")
    if rows:
        eligible_phases = [phase for phase in PHASES if phase in rows]
        index = eligible_phases.index(saved[2]) if saved and saved[2] in eligible_phases else 0
        phase = st.selectbox("Evidence phase", eligible_phases, index=index, format_func=PHASES.get,
                             key="pair_phase", on_change=clear_pair_evidence)
        if st.button("Add to on-screen Match Plan"):
            st.session_state["plan_pair"] = (batter, bowler, phase, st.session_state["seasons"])
            st.success(f"{PHASES[phase]} evidence added to the on-screen Match Plan only.")


def show_pair_evidence(database, identity, names, bowler_names):
    saved = st.session_state.get("plan_pair")
    if not saved:
        return
    batter, bowler, phase, seasons = saved
    if (seasons != st.session_state["seasons"] or batter not in st.session_state["batters"]
            or bowler not in st.session_state.get("bowlers", []) or bowler not in bowler_names):
        return
    row = pair_rows(database, identity, batter, bowler).get(phase)
    if not row:
        return
    st.subheader("Selected head-to-head evidence")
    st.table([{
        "Matchup": f"{names[batter]} vs {bowler_names[bowler]}", "Phase": PHASES[phase],
        "Runs": row["runs"], "Balls faced": row["balls"], "Credited dismissals": row["dismissals"],
        "Matches with balls faced": row["matches"], "Seasons with balls faced": row["seasons"],
    }])
    st.caption(f"{PAIR_HISTORY} Descriptive only; not included in the HTML download.")
    st.button("Remove head-to-head evidence", on_click=clear_pair_evidence)


def match_plan_view(database, identity, cutoff, names, bowler_names):
    st.header("Match Plan")
    first, last = st.session_state["seasons"]
    team = st.session_state["opposition"]
    st.html(f'<section class="mr-brief" aria-label="Opposition briefing"><h2>{escape(team)}</h2>'
            f'<p>Historical seasons: {first}–{last} &nbsp; | &nbsp; Data cutoff: {escape(cutoff)}</p></section>')
    show_pair_evidence(database, identity, names, bowler_names)
    batters, results = selected_matchups(database, identity, names)
    if not batters:
        return
    findings, counts = briefing(batters, results)
    metric_cards([("Selected batters", len(batters), "Current shortlist"),
                  ("High priority", counts["High"], "High-trust candidate"),
                  ("Medium priority", counts["Medium"], "Medium-trust candidate"),
                  ("No priority", counts["None"], "No High or Medium candidate")])
    st.caption("Each selected batter counts once, by their single priority candidate. "
               "High is prioritised over Medium when both are present.")
    st.info(REVIEW)
    for label, heading in (("High", "High trust · Supported"), ("Medium", "Medium trust · Cautionary")):
        if not counts[label]:
            continue
        st.subheader(heading)
        for name, row, _, slice_counts in findings:
            if row and row["trust"]["label"] == label:
                priority_card(name, row, slice_counts)
    other = [{"Batter": name, "Evidence": group, "No clear signal": slice_counts["No clear signal"],
              "Insufficient evidence": slice_counts["Insufficient evidence"]}
             for name, row, group, slice_counts in findings if row is None]
    if other:
        st.subheader("Other selected batters")
        st.table(other)
        st.caption("No clear signal means an assessed slice did not meet the threshold. "
                   "Insufficient evidence includes unavailable, missing and Low-trust slices.")
    omitted = sum(slice_counts["Other review candidates omitted"] for *_, slice_counts in findings)
    if omitted:
        st.caption(f"Additional review candidates omitted: {omitted}. See Batter Analysis for all six slices per batter.")
    html = render_match_plan(team, batters, results, cutoff=cutoff, seasons=(first, last))
    st.download_button("Download one-page HTML", html, file_name="matchup-room-plan.html",
                       mime="text/html", type="primary", on_click="ignore")
    st.caption("Open the file in your browser and print or save to PDF. A4 layout.")


def priority_card(name, row, slice_counts):
    trust = row["trust"]
    with st.container(border=True):
        st.markdown(f"#### {name}")
        st.markdown(f'**{PHASES[row["phase"]]} / {row["style"].title()}**')
        st.html(trust_badge(trust["label"]))
        metric_cards([("Strike rate", number(row["strike_rate"], 2), "Runs per 100 balls"),
                      ("League benchmark", number(row["benchmark_strike_rate"], 2), "Same phase and type"),
                      ("Shrunk gap", number(trust["shrunk_gap"], 2, signed=True), "Strike-rate points")])
        assessment, interval = interval_assessment(trust)
        fields = [("Benchmarked balls", number(trust["balls"])), ("Distinct matches", number(trust["matches"])),
                  ("Qualifying seasons below league", f'{trust["negative_qualifying_seasons"]} of {trust["qualifying_seasons"]}'),
                  ("90% raw-gap interval", f"{assessment}: {interval}" if interval else assessment)]
        reasons = ""
        if trust["label"] == "Medium":
            reasons = "<ul>" + "".join(f"<li>{escape(reason)}</li>" for reason in trust["reasons"][1:]) + "</ul>"
        st.html(f'<section class="mr-evidence"><h5>Why this qualifies</h5>{labelled_fields(fields)}{reasons}'
                f'<h5>Other matchups</h5>{labelled_fields(slice_counts.items())}</section>')


METHODS = {"base_rate": "Base rate", "raw_gap": "Raw gap",
           "sample_size_only": "Sample-size-only", "shrunk_gap": "Shrunk gap"}
REASON_NAMES = {"missing_slice": "No test slice", "insufficient_test_balls": "Fewer than 12 balls",
                "missing_test_benchmark": "Missing test benchmark"}


def show_persistence_comparison(rows):
    bars = []
    for row in rows:
        if row["persistence_rate"] is None:
            continue
        group = row["trust_group"]
        method = METHODS[row["method"]]
        label = method if group == "All" else f"{method} · {group}"
        if group == "Low":
            label += " (diagnostic)"
        bars.append((label, row["persistence_rate"], percent(row["persistence_rate"]),
                     f'{row["persistent"]:,} persistent of {row["tested"]:,} tested',
                     "#778391" if group == "Low" else "#15634D" if row["method"] == "shrunk_gap" else "#223D56"))
    if not bars:
        st.caption("No persistence rates to chart; there are no tested observations in these rows.")
        return

    bar_chart("Development persistence comparison", bars, maximum=1,
              axis="Persistence among tested observations", ticks=["0%", "50%", "100%"])
    st.caption("Bars show persistent ÷ tested, not flags ÷ candidates. Rows with no "
               "tested observations are N/A in the table, not zero. Low is diagnostic only.")


def backtest_view(path, identity):
    st.header("Backtest Results")
    st.caption("Development evaluation · Expanding history from 2018 · Pre-season classifications.")
    try:
        rows = read_backtest(path, identity)
    except (OSError, ValueError, TypeError) as error:
        st.warning(f"Development report unavailable: {error}" if not isinstance(error, OSError)
                   else "Development report unavailable: generate the local summary first.")
        st.code(REBUILD, language="bash")
        return
    scope = st.selectbox("Test season", ["Overall", 2021, 2022, 2023, 2024])
    season = None if scope == "Overall" else scope
    focus = [row for row in rows if row["test_season"] == season]
    summary = {(row["method"], row["trust_group"]): row for row in focus}

    def comparison(method, trust, label):
        row = summary[method, trust]
        return label, percent(row["persistence_rate"]), f'{row["persistent"]:,} persistent of {row["tested"]:,} tested'

    metric_cards([comparison("base_rate", "All", "Base rate"),
                  comparison("sample_size_only", "All", "Sample-size-only"),
                  comparison("shrunk_gap", "High+Medium", "Shrunk High + Medium")])
    with st.container(border=True):
        st.markdown("**What the development comparison shows**")
        st.write(BACKTEST_LIMIT + " Shrinkage did not demonstrate a consistent advantage over the sample-size-only rule.")
        st.caption("The candidate pool is shared, but each rule flags a different set and may have a different tested population. "
                   "Raw versus sample-size-only shows the effect of the sample gate; sample-size-only versus Shrunk High+Medium "
                   "shows the effect of shrinkage at the same gate. Differences are descriptive, not like-for-like evidence of superiority.")
    breakdown = st.checkbox("Show all trust breakdowns")
    visible = [row for row in focus if breakdown or row["trust_group"] == "All"
               or row["method"] == "shrunk_gap"]
    show_persistence_comparison(visible)
    st.subheader("Results and coverage")
    st.dataframe([{
        "Method": METHODS.get(row["method"], row["method"]),
        "Trust": "Low (diagnostic)" if row["trust_group"] == "Low" else row["trust_group"],
        "Candidates": row["candidate_count"], "Flags": number(row["flags"]),
        "Tested": row["tested"], "Untestable": row["untestable"], "Persistent": row["persistent"],
        "Coverage": percent(row["flag_coverage"]), "Persistence": percent(row["persistence_rate"]),
        "Mean future gap": number(row["mean_future_gap"], 2, signed=True),
    } for row in visible], hide_index=True, width="stretch")
    with st.expander("Why some flags were untestable"):
        st.dataframe([{
            "Method": METHODS.get(row["method"], row["method"]),
            "Trust": "Low (diagnostic)" if row["trust_group"] == "Low" else row["trust_group"],
            **{label: row["untestable_reasons"].get(reason, 0) for reason, label in REASON_NAMES.items()},
        } for row in visible], hide_index=True, width="stretch")
    st.caption("Coverage = flags ÷ historical candidates. Persistence = persistent ÷ tested. "
               "The base rate scores all evaluable candidates; it does not flag. Testable means ≥12 balls "
               "and a valid season benchmark. The mean future gap uses tested observations only.")
    st.caption("Repeated batter observations are not independent. Results are development-only and "
               "do not demonstrate a tactical effect.")


def method_view(database, identity):
    st.header("Method & Data")
    with st.container(border=True):
        st.subheader("Eligibility and scoring")
        st.markdown(
            "Standard-length innings only; exclude no-results, super overs and shortened innings. "
            "Wides are not balls faced; no-balls count. Unknown bowling styles stay in coverage, not matchups.\n\n"
            "Strike rate is batter runs per 100 balls. Batter dots count no runs off the bat, even if the team "
            "scored extras. Boundaries exclude non-boundary fours and sixes. Dismissals are credited to the bowler, "
            "so run-outs are excluded. Standard phases: overs 1–6, 7–15 and 16–20."
        )
    with st.container(border=True):
        st.subheader("League benchmark and personal context")
        st.write(
            "The league rate pools batter runs and balls in the same season, phase and style, then weights seasons "
            "by the selected batter's balls. Personal context pools the other known style in overlapping seasons. "
            "Shrinkage uses k = 60; flag threshold is −10."
        )
    with st.container(border=True):
        st.subheader("Trust criteria and uncertainty")
        st.write(
            "Minimum: 30 balls, 10 matches and 2 seasons. High also requires 90 balls, three seasons with at least "
            "10 balls each, at least two-thirds of qualifying seasons below league, and a 90% interval entirely "
            "below zero. Medium is otherwise flagged with minimum evidence; Low is diagnostic. The interval uses "
            "2,000 season-stratified match resamples and seed 42; benchmarks stay fixed."
        )
    coverage = cached_coverage(database, identity)
    st.subheader("Bowling-style coverage")
    st.dataframe([{
        "Season": str(row["season"] or "Overall"), "Mapping": row["mode"],
        "Eligible deliveries": row["eligible_deliveries"],
        "Unknown deliveries": row["unknown_deliveries"],
        "Classified share": percent(1 - row["unknown_deliveries"] / row["eligible_deliveries"])
        if row["eligible_deliveries"] else "N/A",
    } for row in coverage], hide_index=True, width="stretch")
    with st.container(border=True):
        st.subheader("Sources and limitations")
        st.write("Usual bowler style is not the actual delivery variation. Retrospective classifications are "
                 "for batter analysis; backtests use pre-season evidence only.")
        st.markdown("Match data: [Cricsheet](https://cricsheet.org/) ([ODC-BY 1.0](https://opendatacommons.org/licenses/by/1-0/)). "
                    "Public seed v1 uses dated Wikipedia revisions with attribution. "
                    "E009–E011 development method is frozen for V1; hold-out evaluation is pending.")


def main():
    st.set_page_config(page_title="Matchup Room · IPL opposition workspace", layout="wide")
    st.html(Path(__file__).with_name("workspace.css"))
    st.html(f"<style>{BRAND_CSS}</style>")
    st.sidebar.html(brand())
    view = st.sidebar.radio("Workspace", VIEWS)
    st.html(brand(title=True))
    st.caption(DEVELOPMENT)

    database = Path(os.environ.get("MATCHUP_ROOM_DATABASE", ROOT / "data" / "development.sqlite"))
    report = Path(os.environ.get("MATCHUP_ROOM_BACKTEST", REPORT_PATH))
    local_bundle = os.environ.get("MATCHUP_ROOM_BUNDLE")
    explicit_inputs = "MATCHUP_ROOM_DATABASE" in os.environ or "MATCHUP_ROOM_BACKTEST" in os.environ
    if local_bundle is not None or (not explicit_inputs and not database.is_file()):
        try:
            bundle = None if local_bundle is None else Path(local_bundle)
            cache = Path(os.environ.get("MATCHUP_ROOM_RELEASE_CACHE", CACHE))
            database, report = install_bundle(bundle, cache=cache)
        except (OSError, ValueError) as exc:
            st.warning(f"The public development release is unavailable or could not be verified: {exc}")
            st.caption("See the runnable release instructions in the README. No other dataset was loaded.")
            return
    if not database.is_file():
        st.warning("Development database missing. Build it from the project root, then reload this page.")
        st.code(BUILD, language="bash")
        return
    try:
        identity = report_identity(database)
        cache_identity = workspace_cache_identity(identity)
        cutoff, names, suggestions = cached_setup(database, cache_identity)
        if not suggestions or not cutoff:
            st.info("No development batting appearances are available in this database. Rebuild the 2018–2024 data.")
            return
        st.sidebar.caption(f"Data cutoff: {cutoff}")
        if st.session_state.get("opposition") not in suggestions:
            st.session_state["opposition"] = next(iter(suggestions))
            reset_batters(suggestions)
        st.session_state.setdefault("seasons", (2018, 2024))
        # Keep the planning controls mounted on every route so Streamlit does not
        # clear the selected opposition, batters or years when changing views.
        if view == "Match Setup":
            setup_view(database, cache_identity, names, suggestions, cutoff)
        else:
            with st.sidebar.expander("Edit setup"):
                bowler_names = setup_view(database, cache_identity, names, suggestions, cutoff, compact=True)
            if view == "Batter Analysis":
                analysis_view(database, cache_identity, names)
            elif view == "Head-to-Head":
                head_to_head_view(database, cache_identity, names, bowler_names)
            elif view == "Match Plan":
                match_plan_view(database, cache_identity, cutoff, names, bowler_names)
            elif view == "Backtest Results":
                backtest_view(report, identity)
            else:
                method_view(database, cache_identity)
    except (sqlite3.Error, OSError, ValueError):
        st.error("The development inputs could not be read or verified. Rebuild the database and "
                 "check that the committed public seed v1 is unchanged.")
        st.code(BUILD, language="bash")


if __name__ == "__main__":
    main()
