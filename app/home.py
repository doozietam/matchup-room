"""Landing page: decorative art is independent of the verified snapshot figures."""
from base64 import b64encode
from math import cos, pi, sin

import streamlit as st

from app.data import read_backtest
from app.presentation import bar_chart, metric_cards
from src.release_bundle import MANIFEST, read_manifest


DESTINATIONS = {
    "Match Setup": "Choose teams and edit historical shortlists.",
    "Batter Analysis": "Inspect six phase and bowling-type matchups.",
    "Head-to-Head": "Compare one batter with one bowler.",
    "Match Plan": "Group evidence and export a coaching brief.",
    "Backtest Results": "Check persistence, coverage and limitations.",
    "Method & Data": "Trace eligibility, provenance and coverage.",
    "Metrics Explained": "Learn the terms and try shrinkage.",
}


def navigate(view):
    st.session_state["workspace_view"] = view


def svg_image(markup, css_class):
    # Streamlit sanitizes inline SVG elements. Embed only our own static artwork.
    markup = markup.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1)
    data = b64encode(markup.encode("utf-8")).decode("ascii")
    return f'<img alt="" aria-hidden="true" class="{css_class}" src="data:image/svg+xml;base64,{data}">'


def field_art():
    petals = []
    for shift, fill in ((0, "#9A87FF"), (1.5, "#43CDE4")):
        points = []
        for i in range(240):
            angle = 2 * pi * i / 240
            radius = 70 + 18 * sin(4 * angle + shift) + 12 * cos(3 * angle - shift)
            points.append(f"{120 + radius * cos(angle):.1f},{120 + radius * sin(angle):.1f}")
        petals.append(f'<polygon points="{" ".join(points)}" fill="{fill}" fill-opacity=".32" stroke="{fill}"/>')
    return svg_image(('<svg viewBox="0 0 240 240" aria-hidden="true" class="mr-field">'
            '<circle cx="120" cy="120" r="113" fill="none" stroke="#444978"/>'
            '<circle cx="120" cy="120" r="80" fill="none" stroke="#2B3056"/>'
            + "".join(petals) + '<path d="M120 10V230M10 120H230" stroke="#A5ADD1" opacity=".35"/>'
            '<rect x="111" y="97" width="18" height="46" fill="#14172E" stroke="#EEEEFE"/>'
            '<path d="M110 102h20m-20 36h20" stroke="#EEEEFE"/></svg>'), "mr-field")


def hero():
    with st.container(key="landing_hero"):
        bat = svg_image('<svg viewBox="0 0 20 90"><rect x="8" y="1" width="4" height="27" rx="2" fill="#929abe"/><path d="M7 27h6l4 9v48q-7 6-14 0V36z" stroke="#9685ec" fill="#8577bd"/></svg>', "mr-bat")
        ball = svg_image('<svg viewBox="0 0 40 40"><circle cx="20" cy="20" r="18" fill="#248ca9"/><path d="M13 4q22 16 0 32m3-33q22 17 0 34" stroke="#e5faff" stroke-dasharray="2 1" fill="none"/></svg>', "mr-ball")
        trend = svg_image('''<svg viewBox="0 0 800 240" preserveAspectRatio="none"><path d="M-10 180L75 144 165 172 255 106 345 116 452 70 554 90 654 42 820 62" fill="none" stroke="#43CDE4" stroke-width="3"/></svg>''', "mr-trend")
        st.html(f"""<div class="mr-hero"><div aria-hidden="true" class="mr-hero-art">
            <div class="mr-bars"><i></i><i></i><i></i><i></i><i></i></div>{trend}{bat}{ball}</div>
          <small>EVIDENCE-FIRST OPPOSITION INTELLIGENCE</small><h1>Matchup <span>Room</span></h1>
          <h2>Can you trust this matchup?</h2><p>Compare every batter with the league by phase and bowling type.
          See how much evidence sits behind each finding, and check whether past findings held up in later seasons.</p></div>""")
        a, b = st.columns(2)
        a.button("Start with Match Setup", type="primary", on_click=navigate, args=("Match Setup",), width="stretch")
        b.button("See the backtest", on_click=navigate, args=("Backtest Results",), width="stretch")
        st.html('<div class="mr-tags"><span>Pace vs spin</span><span>Powerplay · Middle · Death</span>'
                '<span>Trust labels</span><span>One-page match plan</span></div>')
        if st.toggle("Pause animation", key="pause_hero"):
            st.html("<style>.mr-hero-art * {animation-play-state:paused !important}</style>")


def home_view(report, identity):
    hero()
    manifest = read_manifest(MANIFEST)
    try:
        rows = read_backtest(report, identity)
    except (OSError, ValueError, TypeError):
        rows = []
    pooled = {(r["method"], r["trust_group"]): r for r in rows if r["test_season"] is None}
    base = pooled.get(("base_rate", "All"))
    counts = manifest["match_counts"]
    metric_cards([("Audited IPL matches", sum(counts.values()), "Release snapshot"),
                  ("Development seasons", len(counts), "2018–2024"),
                  ("Candidate-season observations", f'{base["candidate_count"]:,}' if base else "N/A", "Common test population"),
                  ("Development test seasons", len({r["test_season"] for r in rows if r["test_season"]}) if rows else "N/A",
                   "Expanding historical windows")])
    field, phases = st.columns(2)
    with field:
        st.html(field_art())
        st.caption("Illustrative wagon wheel · no shot-direction data.")
    with phases:
        st.subheader("Every phase. Both bowling types.")
        st.table([{"Phase": phase, "Overs": overs, "Bowling types": "Pace · Spin"}
                  for phase, overs in (("Powerplay", "1–6"), ("Middle", "7–15"), ("Death", "16–20"))])
    st.subheader("Opposition workspace")
    for start in range(0, len(DESTINATIONS), 3):
        for col, (view, description) in zip(st.columns(3), list(DESTINATIONS.items())[start:start + 3]):
            with col.container(border=True):
                st.button(view, key="home_" + view, on_click=navigate, args=(view,), width="stretch")
                st.caption(description)
    st.subheader("What the development backtest says")
    if not rows:
        st.info("Verified backtest summary unavailable. See Backtest Results for rebuild instructions.")
        return
    bars = []
    for key, label in ((("base_rate", "All"), "Base rate"), (("sample_size_only", "All"), "Sample-size-only"),
                       (("shrunk_gap", "High+Medium"), "Shrunk High + Medium")):
        r = pooled[key]
        if r["tested"]:
            bars.append((label, r["persistence_rate"], f'{100*r["persistence_rate"]:.2f}%',
                         f'{r["persistent"]} persistent of {r["tested"]} tested', "var(--violet)" if key[0] == "shrunk_gap" else "var(--cyan)"))
    if bars:
        bar_chart("Persistence among tested observations", bars, maximum=1, axis="Share below league next season", ticks=["0%", "50%", "100%"])
    st.caption("Different rules test different populations. High did not outperform Medium; these results do not prove tactical effectiveness.")
