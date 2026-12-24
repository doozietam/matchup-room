"""Match-plan grouping shared by the workspace and HTML renderer."""

from collections import Counter

from app.data import PHASES, STYLES


def strongest_candidate(rows):
    candidates = [row for row in rows if row["trust"]["weakness_flag"]
                  and row["trust"]["label"] in {"High", "Medium"}]
    if not candidates:
        return None, 0
    candidates.sort(key=lambda row: (
        row["trust"]["label"] != "High", row["trust"]["shrunk_gap"],
        -row["trust"]["balls"], row["phase"], row["style"],
    ))
    return candidates[0], len(candidates) - 1


def plan_summary(rows):
    """Describe the priority separately from the evidence in the other slices."""
    candidate, omitted = strongest_candidate(rows)
    labels = Counter(row["trust"]["label"] for row in rows)
    assessed = labels["No clear signal"]
    limited = len(PHASES) * len(STYLES) - len(rows) + labels["Low"] + labels["Unavailable"]
    if candidate is not None:
        category = "Supported" if candidate["trust"]["label"] == "High" else "Cautionary"
    else:
        category = "No clear signal" if assessed else "Insufficient evidence"
    return candidate, category, {"No clear signal": assessed, "Insufficient evidence": limited,
                                 "Other review candidates omitted": omitted}


def briefing(selections, matchup_results):
    batters = [(name, *plan_summary(matchup_results.get(batter_id, []))) for batter_id, name in selections]
    counts = Counter(row["trust"]["label"] if row else "None" for _, row, *_ in batters)
    return batters, counts


def interval_assessment(trust):
    interval = trust["interval"]
    if interval is None:
        return "Unavailable", ""
    low, high = interval
    status = "Entirely below zero" if high < 0 else "Not entirely below zero"
    return status, f"{low:+.2f} to {high:+.2f}"
