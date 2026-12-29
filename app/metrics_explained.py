"""Illustrations only; the production statistics engine is not modified."""

from fractions import Fraction

import streamlit as st

from app.presentation import bar_chart, learning_cards, metric_cards, trust_badge
from src.trust_rating import SHRINKAGE_BALLS, WEAKNESS_THRESHOLD


def illustrative_gap(raw, balls):
    if not balls:
        return None
    return Fraction(str(raw)) * balls / (balls + SHRINKAGE_BALLS)


def trust_explainer():
    metric_cards([("Benchmarked balls", "≥ 30", "Minimum sample"),
                  ("Distinct matches", "≥ 10", "With benchmarked balls"),
                  ("Seasons", "≥ 2", "With benchmarked balls"),
                  ("Weakness flag", "≤ −10", "Unrounded shrunk gap")])
    labels = [
        ("Unavailable", "No computable gap, including zero benchmarked balls."),
        ("Low", "Below any minimum: 30 benchmarked balls, 10 distinct positive-ball matches or 2 seasons. Diagnostic only, even when flagged."),
        ("No clear signal", "Minimums met but not flagged. This is not proof of strength."),
        ("High", "Flagged with minimums met, ≥90 balls and ≥3 qualifying seasons (≥10 benchmarked balls each). At least two thirds of qualifying seasons have strictly negative raw gaps and the entire 90% raw-gap interval is below zero."),
        ("Medium", "Other flagged slices meeting the minimums, including those without an interval."),
    ]
    st.html('<div class="mr-learn">' + "".join(
        f"<article>{trust_badge(label)}<p>{description}</p></article>" for label, description in labels
    ) + "</div>")
    st.markdown("**90% raw-gap interval.** Draw 2,000 samples with replacement (seed 42), resampling whole "
                "matches within every benchmarked season in stable season/match order. Preserve each season’s match count; "
                "a single match stays fixed. Recompute the pooled raw gap with fixed season benchmarks. "
                "The endpoints are the linearly interpolated 5th and 95th percentiles. An undefined interval is N/A. "
                "This measures uncertainty conditional on those benchmarks, not the probability of tactical success.")
    st.html('<figure class="mr-chart"><figcaption>Illustrative interval · not player data</figcaption>'
            '<div class="mr-interval"><span>5th percentile<br>−22</span><i></i><span>95th percentile<br>−6</span></div>'
            '<small>Suppose the resampled raw gaps have percentiles −22 and −6 runs per 100 balls. '
            'These are illustrative endpoints, not measured IPL results. Both are below zero; the interval alone cannot establish High trust.</small></figure>')


def metrics_view():
    st.header("Metrics Explained")
    st.subheader("What happened at the crease?")
    st.write("Three separate illustrative scorebook samples, each with 10 balls faced: the first records 12 bat runs, "
             "the second records 3 batter dots, and the third records 2 boundary balls. Multiplying by 100 expresses each rate per 100 balls.")
    learning_cards([
        ("Strike rate", "100 × batter runs / balls faced", "100 × 12 / 10 = 120.00 runs per 100 balls. Runs are off the bat; exclude wides, include no-balls."),
        ("Batter dot percentage", "100 × batter dots / balls faced", "100 × 3 / 10 = 30%. The batter scored nothing off the bat on three in ten balls, even if extras added to the team score."),
        ("Boundary percentage", "100 × boundary balls / balls faced", "100 × 2 / 10 = 20%. One in five balls was a genuine boundary four or six. Exclude all-run fours and other non-boundaries."),
    ])
    st.caption("Zero balls gives N/A for rates. A bowler-credited dismissal such as a wide stumping can still count.")
    st.subheader("From league benchmark to shrunk gap")
    st.markdown("**Illustrative scenario · not IPL player data.** Imagine a batter facing pace in the powerplay across two seasons. "
                "Their scorebook shows **27 actual runs** off the bat. Both seasons have a valid league benchmark, "
                "so all **10 + 20 = 30 balls faced** count as benchmarked balls.")
    st.table([
        {"Season": "A", "Batter balls faced": 10, "League SR (runs per 100 balls)": "150", "Expected runs (derived)": 15},
        {"Season": "B", "Batter balls faced": 20, "League SR (runs per 100 balls)": "105", "Expected runs (derived)": 21},
        {"Season": "Total", "Batter balls faced": 30, "League SR (runs per 100 balls)": "Not added", "Expected runs (derived)": 36},
    ])
    st.markdown("**How to read the inputs.** The balls faced and league strike rates are hypothetical inputs. Each league SR represents pooled bat runs "
               "per 100 balls for all batters, including this batter, against pace in that season’s powerplay. "
               "Dividing a strike rate by 100 converts it to runs per ball. The 36 expected runs are calculated, unlike the 27 actual runs in the scorebook. "
               "The 60 in the final step is the frozen shrinkage constant, not balls faced by this batter.")
    learning_cards([
        ("1 · Expected runs", "Sum over seasons: batter balls × season league SR / 100",
         "10 × 150/100 + 20 × 105/100 = 15 + 21 = 36 runs. Dividing by 100 converts each league rate to runs per ball. "
         "At league pace, the same allocation of balls would yield 36 runs."),
        ("2 · Raw gap", "100 × (actual runs − expected runs) / benchmarked balls",
         "100 × (27 − 36) / 30 = −30 runs per 100 balls. The batter scored nine fewer runs than expected; multiplying "
         "by 100 expresses that shortfall on the strike-rate scale. Actual runs, expected runs and balls use only benchmarked observations."),
        ("3 · Shrunk gap", "Raw gap × benchmarked balls / (benchmarked balls + k)",
         "−30 × 30 / (30 + 60) = −10 runs per 100 balls. The 60 is k, a fixed V1 shrinkage constant, not an extra 60 balls faced. "
         "With 30 balls, one third of the raw gap remains; with 60, half remains. The example meets the inclusive −10 flag threshold, but does not establish trust."),
    ])
    with st.container(border=True):
        st.subheader("Try shrinkage")
        st.caption("Illustrative inputs only. Start with the raw gap and benchmarked balls from the example above, or edit either input. The fixed k stays at 60.")
        a, b = st.columns(2)
        raw = a.number_input("Illustrative raw gap", value=-30.0, step=1.0)
        balls = b.number_input("Illustrative benchmarked balls", min_value=0, value=30, step=1)
        gap = illustrative_gap(raw, balls)
        st.write(f"Shrunk gap = raw gap × balls / (balls + k). Your inputs: {raw:+g} × {balls} / ({balls} + {SHRINKAGE_BALLS})."
                 if balls else "With no benchmarked balls there is no observed raw gap to shrink.")
        st.metric("Illustrative shrunk gap", "N/A" if gap is None else f"{float(gap):+.2f}")
        if gap is None:
            st.caption("No balls: the comparison is unavailable.")
        else:
            bar_chart("Magnitude of illustrative gaps", [
                ("Raw gap", abs(raw), f"{raw:+.2f}", "", "var(--muted)"),
                ("Shrunk gap", abs(float(gap)), f"{float(gap):+.2f}", "", "var(--violet)"),
            ], maximum=max(abs(raw), 1), axis="Distance from zero · signed values beside bars",
                ticks=["0", f"{max(abs(raw), 1):g}"])
            st.caption(("Flag threshold met" if gap <= WEAKNESS_THRESHOLD else "Flag threshold not met")
                       + " · Compare the unrounded shrunk gap with −10 (inclusive). A flag alone is not a recommendation.")
    st.subheader("How much evidence is there?")
    trust_explainer()
    st.subheader("Did a historical flag persist?")
    learning_cards([
        ("Base rate", "All evaluable historical candidates", "No flags or flag coverage; establishes how often future raw gaps are negative."),
        ("Raw-gap rule", "Raw gap ≤ −10", "Historical evidence only, without a minimum sample gate."),
        ("Sample-size-only", "Raw gap ≤ −10 + minimums", "Same raw rule, plus 30 balls, 10 matches and 2 seasons."),
        ("Shrunk-gap rule", "Shrunk gap ≤ −10", "High + Medium combines the High- and Medium-trust weakness flags; it is not a separate formula. Low flags are diagnostic only."),
    ])
    st.write("Illustrative backtest: of 10 historical candidates, a rule flags 3. Only 2 flags have enough next-season "
             "balls and a valid benchmark to be tested; 1 of those 2 remains below league. These counts are invented for the example.")
    st.markdown("**Flag coverage** = 100 × all flags / historical candidates. **Persistence** = 100 × persistent flags / tested flags.")
    bar_chart("Illustrative funnel · not development results",
              [(label, count, str(count), "", colour) for label, count, colour in
               [("Historical candidates", 10, "var(--muted)"), ("Flagged", 3, "var(--violet)"),
                ("Testable flags", 2, "var(--cyan)"), ("Persistent flags", 1, "var(--cyan)")]],
              maximum=10, axis="Candidate observations", ticks=["0", "5", "10"])
    metric_cards([("Flag coverage", "3 / 10 = 30%", "All flags ÷ full historical candidate population"),
                  ("Persistence", "1 / 2 = 50%", "Persistent flags ÷ tested flags")])
    st.write("Coverage includes untestable flags. A testable slice has at least 12 balls and a valid test-season benchmark. "
             "Persistence requires a strictly negative future raw gap. The base rate uses evaluable candidates instead of tested flags. "
             "Zero denominators give N/A. Different tested populations and repeated batters limit comparisons; this is not proof of tactical success.")
