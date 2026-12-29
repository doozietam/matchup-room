"""Session-only direct evidence. Keys contain IDs, not display names or historical totals."""

def add_phases(saved, batter, bowler, phases, period):
    additions = [(batter, bowler, phase, tuple(period)) for phase in phases]
    return list(dict.fromkeys(saved + additions))


def reconcile(saved, batters, bowlers, period):
    return [item for item in saved if item[0] in batters and item[1] in bowlers
            and item[3] == tuple(period)]


def groups(saved):
    result = {}
    for batter, bowler, phase, period in saved:
        result.setdefault((batter, bowler, period), []).append(phase)
    return result
