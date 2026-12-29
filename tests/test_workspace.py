"""Exercise the Streamlit routes with small, deterministic evidence fixtures."""

import json
from pathlib import Path
import subprocess
import sys
from types import ModuleType

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from app import data
from app.match_plan import render_match_plan
from src.backtest import TEST_SEASONS, report_identity, summarize_fold


ENTRYPOINT = Path(__file__).resolve().parents[1] / "app" / "workspace.py"


def test_workspace_imports_from_isolated_file_entrypoint(tmp_path):
    # Simulate Streamlit executing the file with its directory, not the repo
    # root, on sys.path. -I ignores inherited PYTHONPATH and the current dir.
    code = """
import runpy
import sys
from pathlib import Path

entrypoint = Path(sys.argv[1]).resolve()
root = entrypoint.parents[1]
assert root not in [Path(path).resolve() for path in sys.path]
sys.path.insert(0, str(entrypoint.parent))
workspace = runpy.run_path(str(entrypoint))
assert callable(workspace["main"])
assert Path(sys.modules["app.branding"].__file__).resolve().parent == entrypoint.parent
assert Path(sys.modules["src.backtest"].__file__).resolve().parent == root / "src"
"""
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, str(ENTRYPOINT)],
        cwd=tmp_path, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("cached_renderer", [False, True], ids=["normal", "older-renderer"])
def test_workspace_startup_does_not_require_new_symbol_from_cached_renderer(monkeypatch, tmp_path, cached_renderer):
    monkeypatch.setenv("MATCHUP_ROOM_DATABASE", str(tmp_path / "missing.sqlite"))
    if cached_renderer:
        # An older Streamlit process can still hold this renderer module in memory.
        old_module = ModuleType("app.match_plan")
        old_module.render_match_plan = render_match_plan
        monkeypatch.setitem(sys.modules, "app.match_plan", old_module)

    ui = AppTest.from_file(str(ENTRYPOINT), default_timeout=30).run()
    assert not ui.exception
    assert "Development database missing" in ui.warning[0].value


def sample_matchup(label="Medium", phase="middle", style="pace"):
    balls, matches, seasons = (90, 15, 3) if label == "High" else (40, 12, 2)
    interval = (-40, -4) if label == "High" else (-40, 4)
    return dict(phase=phase, style=style, runs=42, balls=balls, matches=matches, seasons=seasons,
                strike_rate=105, benchmark_strike_rate=130, balls_without_benchmark=0,
                batter_dot_pct=35, boundary_pct=10, dismissals=2, personal_strike_rate=None,
                personal_balls=0, personal_seasons=0, trust=dict(
                    label=label, reasons=["Example finding.", "Example trust reason."],
                    weakness_flag=label in {"High", "Medium", "Low"},
                    raw_gap=-25, shrunk_gap=-10, interval=interval, interval_reason=None,
                    balls=balls, matches=matches, qualifying_seasons=seasons, negative_qualifying_seasons=seasons))


@pytest.fixture
def workspace(monkeypatch, tmp_path):
    database = tmp_path / "dev.sqlite"
    database.touch()
    report = tmp_path / "report.json"
    monkeypatch.setenv("MATCHUP_ROOM_DATABASE", str(database))
    monkeypatch.setenv("MATCHUP_ROOM_BACKTEST", str(report))
    monkeypatch.setattr(data, "load_setup", lambda _: (
        "2024-05-26", {"a": "First Batter", "b": "Second Batter"},
        {"First Team": {"season": 2024, "batters": ["a"]},
         "Second Team": {"season": 2023, "batters": ["b"]}},
    ))
    monkeypatch.setattr(data, "batter_matchups", lambda _, batter, first, last: (
        [sample_matchup(), sample_matchup("Low", "death", "spin")] if batter == "a" else []
    ))
    monkeypatch.setattr(data, "load_coverage", lambda _: [dict(
        season=2024, mode="retrospective", eligible_deliveries=4, unknown_deliveries=1,
    )])
    return AppTest.from_file(str(ENTRYPOINT), default_timeout=30).run(), database, report


def test_routes_keep_editable_selection_and_show_matchup_evidence(workspace):
    ui, _, _ = workspace
    assert not ui.exception
    assert sum("Cricket opposition intelligence" in item.proto.body for item in ui.get("html")) == 1
    assert any("historical shortlist" in caption.value for caption in ui.caption)
    assert ui.multiselect(key="batters").options == ["First Batter", "Second Batter"]
    ui.selectbox(key="opposition").select("Second Team").run()
    assert ui.multiselect(key="batters").value == ["b"]
    ui.multiselect(key="batters").set_value(["a"]).run()
    ui.slider(key="seasons").set_value((2021, 2024)).run()
    ui.radio[0].set_value("Batter Analysis").run()
    assert ui.multiselect(key="batters").value == ["a"]
    assert ui.slider(key="seasons").value == (2021, 2024)
    full_grid = matchup_grid_html(ui)
    for phase in ("Powerplay", "Middle", "Death"):
        for style in ("Pace", "Spin"):
            assert f"{phase} <small>{style}</small>" in full_grid
    assert '<strong class="mr-cell-gap">-10.00</strong><span class="mr-cell-sample">40 balls faced</span>' in full_grid
    assert "#433526" in full_grid and "#2A2D42" in full_grid
    assert ">N/A</strong>" in full_grid and ">Unavailable</span>" in full_grid
    next(widget for widget in ui.selectbox if widget.label == "Grid phase").select("Death").run()
    filtered_grid = matchup_grid_html(ui)
    assert "Death <small>Pace</small>" in filtered_grid and "Death <small>Spin</small>" in filtered_grid
    assert "Powerplay <small>" not in filtered_grid and "Middle <small>" not in filtered_grid
    assert any("no classified delivery" in info.value for info in ui.info)
    matchup = next(widget for widget in ui.selectbox if widget.label == "Matchup to inspect")
    matchup.select(("middle", "pace")).run()
    assert not ui.exception
    assert {metric.label: metric.value for metric in ui.metric} == {
        "Strike rate": "105.00", "League benchmark": "130.00", "Shrunk gap": "-10.00",
    }
    chart = next(item.proto.body for item in ui.get("html") if "mr-chart" in item.proto.body
                 and "Strike rate versus league benchmark" in item.proto.body)
    assert "Runs per 100 balls" in chart and "105.00" in chart and "130.00" in chart
    ui.radio[0].set_value("Match Plan").run()
    assert any("Cautionary" in block.value for block in ui.subheader)
    panel = next(item.proto.body for item in ui.get("html") if "Why this qualifies" in item.proto.body)
    assert "Benchmarked balls</dt><dd>40" in panel and "Distinct matches</dt><dd>12" in panel
    assert "Not entirely below zero: -40.00 to +4.00" in panel
    assert not any("Death / Spin" in block.value for block in ui.markdown)
    assert ui.get("download_button")[0].label == "Download one-page HTML"
    ui.radio[0].set_value("Method & Data").run()
    assert ui.dataframe[0].value.iloc[0]["Classified share"] == "75.00%"
    ui.radio[0].set_value("Match Setup").run()
    assert ui.selectbox(key="opposition").value == "Second Team"
    ui.multiselect(key="batters").set_value([]).run()
    ui.radio[0].set_value("Match Plan").run()
    assert "Select at least one" in ui.info[0].value
    assert not ui.get("download_button")


def matchup_grid_html(ui):
    return next(item.proto.body for item in ui.get("html") if 'class="mr-grid"' in item.proto.body)


def test_head_to_head_shortlists_evidence_and_cache(workspace, monkeypatch):
    ui, _, _ = workspace
    calls, exports = [], []
    monkeypatch.setattr(data, "load_bowling_setup", lambda _: (
        {"x": "First Bowler", "y": "Second Bowler"},
        {"Second Team": {"season": 2024, "bowlers": ["x"]}},
    ))

    def pair(_, batter, bowler, first, last):
        calls.append((batter, bowler, first, last))
        return {"middle": dict(runs=0, balls=0, dismissals=1, matches=0, seasons=0,
                               strike_rate=None, dot_pct=None, boundary_pct=None)}

    original_download = st.download_button

    def capture_download(label, html, **options):
        exports.append(html)
        return original_download(label, html, **options)

    monkeypatch.setattr(data, "head_to_head", pair)
    monkeypatch.setattr(st, "download_button", capture_download)
    assert ui.selectbox(key="bowling_team").options == ["Second Team"]
    ui.selectbox(key="bowling_team").select("Second Team").run()
    assert ui.multiselect(key="bowlers").value == ["x"]
    ui.multiselect(key="bowlers").set_value(["x", "y"]).run()
    ui.radio[0].set_value("Head-to-Head").run()
    assert not ui.exception
    assert calls == [("a", "x", 2018, 2024)]
    table = ui.table[0].value
    assert table["Evidence"].tolist() == ["No eligible encounters", "Recorded deliveries; zero balls faced",
                                          "No eligible encounters"]
    assert table.loc[1, ["Strike rate", "Credited dismissals", "Matches with balls faced",
                          "Seasons with balls faced"]].tolist() == ["N/A", "1", "0", "0"]
    next(button for button in ui.button if button.label == "Save selected phases").click().run()
    ui.selectbox(key="pair_bowler").select("y").run()
    assert calls[-1] == ("a", "y", 2018, 2024)
    next(button for button in ui.button if button.label == "Save selected phases").click().run()
    ui.radio[0].set_value("Match Plan").run()
    assert all(any(pair in item.value for item in ui.markdown) for pair in ("First Batter vs First Bowler", "First Batter vs Second Bowler"))
    assert len([item for item in ui.get("html") if 'class="mr-phase"' in item.proto.body]) == 2
    assert "Second Bowler" in exports[-1] and "2 of 2; omitted: 0" in exports[-1]
    assert calls == [("a", "x", 2018, 2024), ("a", "y", 2018, 2024)]
    ui.slider(key="seasons").set_value((2022, 2024)).run()
    assert not any(block.value == "Selected head-to-head evidence" for block in ui.subheader)
    ui.radio[0].set_value("Head-to-Head").run()
    assert calls[-1][2:] == (2022, 2024)
    ui.selectbox(key="opposition").select("Second Team").run()
    assert ui.selectbox(key="bowling_team").value is None
    assert not ui.exception


def test_other_batters_show_separate_counts_for_mixed_evidence(workspace, monkeypatch):
    ui, _, _ = workspace
    monkeypatch.setattr(data, "batter_matchups", lambda *_: [
        sample_matchup("No clear signal"), sample_matchup("Low", "death", "spin"),
    ])
    ui.radio[0].set_value("Match Plan").run()
    assert not ui.exception
    row = ui.table[0].value.iloc[0].to_dict()
    assert row == {"Batter": "First Batter", "Evidence": "No clear signal",
                   "No clear signal": 1, "Insufficient evidence": 5}


def test_edits_update_grid_and_exact_download_without_stale_cache(workspace, monkeypatch):
    ui, _, _ = workspace
    calls, downloads = [], []
    download = st.download_button

    def matchup(_, batter, first, last):
        calls.append((batter, first, last))
        row = sample_matchup()
        row["balls"] = row["trust"]["balls"] = 40 + first - 2018 + (10 if batter == "b" else 0)
        return [row]

    def capture_download(label, html, **options):
        downloads.append(html)
        return download(label, html, **options)

    monkeypatch.setattr(data, "batter_matchups", matchup)
    monkeypatch.setattr(st, "download_button", capture_download)
    ui.radio[0].set_value("Batter Analysis").run()
    assert "40 balls faced" in matchup_grid_html(ui)
    ui.radio[0].set_value("Match Plan").run()
    assert "First Batter" in downloads[-1] and "2018–2024" in downloads[-1]
    assert "40 benchmarked balls · 12 distinct matches" in downloads[-1]

    ui.multiselect(key="batters").set_value(["b"]).run()
    assert "Second Batter" in downloads[-1] and "First Batter" not in downloads[-1]
    assert "50 benchmarked balls" in downloads[-1] and "12 distinct matches" in downloads[-1]
    ui.slider(key="seasons").set_value((2022, 2024)).run()
    assert "2022–2024" in downloads[-1] and "54 benchmarked balls" in downloads[-1]
    ui.radio[0].set_value("Batter Analysis").run()
    assert "54 balls faced" in matchup_grid_html(ui)
    ui.radio[0].set_value("Match Plan").run()
    assert "54 benchmarked balls" in downloads[-1] and "12 distinct matches" in downloads[-1]
    assert not ui.exception
    assert calls == [("a", 2018, 2024), ("b", 2018, 2024), ("b", 2022, 2024)]


def test_report_missing_stale_and_valid(workspace):
    ui, database, report = workspace
    ui.radio[0].set_value("Backtest Results").run()
    assert "generate the local summary" in ui.warning[0].value
    assert "src.backtest --output" in ui.code[0].value
    report.write_text("{}", encoding="utf-8")
    ui.run()
    assert "stale" in ui.warning[0].value
    rows = [row for season in (None, *TEST_SEASONS) for row in summarize_fold([], season)]
    identity = report_identity(database)
    report.write_text(json.dumps({"provenance": identity, "summary": rows[:-1]}), encoding="utf-8")
    ui.run()
    assert "incomplete" in ui.warning[0].value
    report.write_text(json.dumps({"provenance": identity, "summary": rows}), encoding="utf-8")
    ui.run()
    assert not ui.exception
    assert any("High did not outperform Medium" in item.value for item in ui.markdown)
    assert list(ui.dataframe[0].value["Persistence"]) == ["N/A"] * 7
    assert not any("Development persistence comparison" in item.proto.body for item in ui.get("html"))
    assert "Low (diagnostic)" in list(ui.dataframe[0].value["Trust"])
    report.write_text(json.dumps({"provenance": identity, "summary": populated_report_rows()}), encoding="utf-8")
    ui.run()
    chart = next(item.proto.body for item in ui.get("html") if "Development persistence comparison" in item.proto.body)
    assert "0%" in chart and "100%" in chart and "2 persistent of 3 tested" in chart
    assert ui.dataframe[0].value.iloc[0]["Persistence"] == "66.67%"
    database.write_bytes(b"changed snapshot")
    ui.run()
    assert "stale" in ui.warning[0].value


def populated_report_rows():
    cohort = [dict(trust_label="Medium", future_gap=gap, raw_flag=True, sample_size_flag=True,
                   shrunk_flag=True, persisted=None if gap is None else gap < 0,
                   untestable_reason="missing_slice" if gap is None else None)
              for gap in (-20, -5, 0, None)]
    return [row for season in (None, *TEST_SEASONS)
            for row in summarize_fold(cohort if season in (None, 2021) else [], season)]


@pytest.mark.parametrize("field, value", [
    ("tested", True), ("tested", -1), ("persistent", 4), ("persistence_rate", "66.67%"),
    ("persistence_rate", 0.5), ("flag_coverage", 0), ("mean_future_gap", float("nan")),
    ("untestable_reasons", []), ("untestable_reasons", {"missing_slice": 2}),
    ("untestable_reasons", {"unknown_reason": 1}), ("test_season", []), ("diagnostic_only", "false"),
])
def test_rejects_invalid_report_fields(tmp_path, field, value):
    report = tmp_path / "report.json"
    rows = populated_report_rows()
    rows[0][field] = value
    report.write_text(json.dumps({"provenance": {}, "summary": rows}), encoding="utf-8")
    with pytest.raises(ValueError, match="The report"):
        data.read_backtest(report, {})


def test_inconsistent_report_offers_rebuild(workspace):
    ui, database, report = workspace
    identity = report_identity(database)
    rows = populated_report_rows()
    overall = rows[0]
    # The row is internally valid, but disagrees with the four folds combined.
    overall.update(persistent=3, persistence_rate=1.0)
    report.write_text(json.dumps({"provenance": identity, "summary": rows}), encoding="utf-8")
    ui.radio[0].set_value("Backtest Results").run()
    assert not ui.exception
    assert "seasonal folds" in ui.warning[0].value
    assert "src.backtest --output" in ui.code[0].value


def test_workspace_cache_identity_includes_summary_sql(tmp_path, monkeypatch):
    sql = tmp_path / "sql"
    sql.mkdir()
    summary = sql / "matchup_summary.sql"
    monkeypatch.setattr(data, "ROOT", tmp_path)
    identity = {"format": 1}
    summary.write_text("SELECT 1", encoding="ascii")
    before = data.workspace_cache_identity(identity)
    summary.write_text("SELECT 2", encoding="ascii")
    assert data.workspace_cache_identity(identity) != before


def test_missing_database(workspace):
    ui, database, _ = workspace
    database.unlink()
    ui.run()
    assert "Development database missing" in ui.warning[0].value
    assert "src.ingest_development" in ui.code[0].value


def test_download_html_escapes_names_and_omits_low_trust_candidates():
    selections = [("a", "O'Name <test>"), ("b", "Diagnostic Only"), ("c", "No Data"),
                  ("d", "Mixed Without Candidate"), ("e", "Medium Candidate")]
    html = render_match_plan("Team <script>", selections, {
        "a": [sample_matchup("High"), sample_matchup("Medium", "powerplay"),
              sample_matchup("No clear signal", "powerplay", "spin")],
        "b": [sample_matchup("Low", "death", "spin")],
        "d": [sample_matchup("No clear signal"), sample_matchup("Low", "death", "spin")],
        "e": [sample_matchup("Medium", "middle", "spin"), sample_matchup("Unavailable", "death", "spin")],
    }, cutoff="2024-05-26", seasons=(2018, 2024))
    assert html.startswith("<!doctype html>")
    assert "<script>" not in html and "&lt;script&gt;" in html and "&lt;test&gt;" in html
    assert "Middle · Pace" in html and "Additional review candidates omitted: 1" in html
    assert "Example trust reason." in html
    assert "Death · Spin" not in html and "Powerplay · Pace" not in html
    assert "<article class='priority-card high'>" in html and "O&#x27;Name &lt;test&gt;" in html
    assert "<span class='trust high'>High trust</span>" in html
    assert "· Insufficient evidence</small>" in html
    assert "<small>· No clear signal</small>" in html
    other_table = html.split("<h2>Batters without a priority finding</h2>")[1]
    assert "Mixed Without Candidate" in other_table and "<td class='num'>1</td><td class='num'>5</td>" in other_table
    assert "90 benchmarked balls · 15 distinct matches · 3 of 3 qualifying seasons below league" in html
    assert "<b>90% raw-gap interval:</b> Entirely below zero (-40.00 to -4.00)" in html
    assert "Other slices: 1 no clear signal · 3 insufficient evidence · 1 additional review candidates omitted." in html
    assert "Cricket opposition intelligence" not in html
    assert "Medium trust" in html and "Middle · Spin" in html
    assert "1</b><span>High priority" in html and "1</b><span>Medium priority" in html and "3</b><span>Without priority" in html
    assert "26 May 2024" in html and "@page { size: A4" in html and "High did not outperform Medium" in html
    assert "Cricsheet</a> (ODC-BY 1.0)" in html and "dated Wikipedia revisions" in html


def test_opposition_brief_has_official_theme_palettes_and_ink_friendly_print():
    from pathlib import Path

    css = Path(data.ROOT, "app", "print_brief.css").read_text(encoding="utf-8")
    for colour in (
        "#0C0D20", "#14172E", "#2B3056", "#EEEEFE", "#A5ADD1", "#9A87FF", "#43CDE4",
        "#F4F5FC", "#FFFFFF", "#DDE1F1", "#171A35", "#57617A", "#6C4DE7", "#087F98",
    ):
        assert colour in css
    assert "@media (prefers-color-scheme: dark)" in css
    assert "@media print" in css
    print_css = css.split("@media print", 1)[1]
    assert "--brief-background: #FFFFFF" in print_css
    assert "--brief-text: #111111" in print_css
    assert "--brief-high-bg: #FFFFFF" in print_css
    assert "--brief-medium-bg: #FFFFFF" in print_css
    assert "display: none" not in print_css and "visibility: hidden" not in print_css


def test_home_navigation_and_illustrative_calculator(workspace):
    ui, _, _ = workspace
    assert ui.radio(key="workspace_view").value == "Home"
    def press(label):
        next(button for button in ui.button if button.label == label).click().run()

    press("Start with Match Setup")
    assert ui.radio[0].value == "Match Setup"
    ui.radio[0].set_value("Home").run()
    press("See the backtest")
    assert ui.radio[0].value == "Backtest Results"
    ui.radio[0].set_value("Home").run()
    press("Metrics Explained")
    assert ui.metric[0].value == "-10.00"
    ui.number_input[1].set_value(0).run()
    assert ui.metric[0].value == "N/A"
    ui.number_input[1].set_value(60).run()
    assert ui.metric[0].value == "-15.00"
    assert not ui.exception


def test_saved_phase_management(workspace, monkeypatch):
    ui, _, _ = workspace
    monkeypatch.setattr(data, "load_bowling_setup", lambda _: (
        {"x": "First Bowler"}, {"Second Team": {"season": 2024, "bowlers": ["x"]}},
    ))
    row = dict(runs=1, balls=1, matches=1, seasons=1, dismissals=0,
               strike_rate=100, dot_pct=0, boundary_pct=0)
    monkeypatch.setattr(data, "head_to_head", lambda *_: dict.fromkeys(data.PHASES, row))
    ui.selectbox(key="bowling_team").select("Second Team").run()
    ui.multiselect(key="batters").set_value(["a", "b"]).run()
    ui.radio[0].set_value("Head-to-Head").run()
    ui.multiselect(key="save_phases:a:x:2018:2024").set_value(list(data.PHASES)).run()

    def press(label):
        next(button for button in ui.button if button.label == label).click().run()

    press("Save selected phases")
    press("Save selected phases")
    assert len(ui.session_state["saved_pairs"]) == 3
    ui.selectbox(key="pair_batter").select("b").run()
    press("Save selected phases")
    ui.radio[0].set_value("Match Plan").run()
    assert len(ui.session_state["saved_pairs"]) == 4
    press("Remove Middle")
    assert len(ui.session_state["saved_pairs"]) == 3
    ui.multiselect(key="batters").set_value(["a"]).run()
    assert len(ui.session_state["saved_pairs"]) == 2
    assert any("1 saved pair-phase" in item.value for item in ui.info)
    assert not any(button.label == "Clear all saved comparisons" for button in ui.button)
    ui.checkbox(key="confirm_clear").check().run()
    press("Clear all saved comparisons")
    assert not ui.session_state["saved_pairs"]
    assert not ui.exception


def test_dense_and_short_briefs_account_for_every_saved_phase():
    from app.match_plan import direct_summary

    row = {"Matchup": "A < B", "Phase": "Death", "Runs": 1, "Balls faced": 2,
           "Credited dismissals": 0, "Matches with balls faced": 1, "Seasons with balls faced": 1}
    assert direct_summary([], 11) == ""
    short = direct_summary([row] * 3, 5)
    assert "2 of 3; omitted: 1" in short and short.count("A &lt; B") == 2
    dense = direct_summary([row] * 3, 6)
    assert "1 of 3; omitted: 2" in dense and dense.count("A &lt; B") == 1 and "Death" in dense


def test_transparency_and_learning_sections(workspace):
    ui, _, _ = workspace
    ui.radio[0].set_value("Method & Data").run()
    html = " ".join(item.proto.body for item in ui.get("html"))
    for term in ("Eligible deliveries", "Powerplay", "Eligibility and scoring", "Shrinkage and trust assessment",
                 "90% raw-gap interval", "Unavailable", "Medium", "Retrospective", "Pre-season"):
        assert term in html
    assert "75.00%" in html and "N/A" in html
    ui.radio[0].set_value("Metrics Explained").run()
    html = " ".join(item.proto.body for item in ui.get("html"))
    for term in ("Batter dot percentage", "Boundary percentage", "Raw gap", "Shrunk gap",
                 "5th percentile", "95th percentile", "Illustrative funnel", "3 / 10", "1 / 2"):
        assert term in html
    # Compare magnitudes but keep the sign visible; a rounded value must not set the flag.
    ui.number_input[0].set_value(-29.999).run()
    assert ui.metric[0].value == "-10.00"
    assert any("Flag threshold not met" in cap.value for cap in ui.caption)
    assert not ui.exception
