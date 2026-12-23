"""Load reviewed development-only bowling-style facts and report coverage."""
import argparse
from contextlib import closing
from datetime import date, datetime
import json
from pathlib import Path
import re
import sqlite3


SQL = Path(__file__).resolve().parents[1] / "sql" / "bowling_styles.sql"
START, END = "2018-01-01", "2025-01-01"
RETRO = "bowling_styles_retrospective"
EARLY = "bowling_styles_preseason"
PUBLIC_SEED_V1 = "e008-public-v1"
BASE = """
FROM deliveries d JOIN matches m USING (match_id)
JOIN innings i USING (match_id, innings_number)
WHERE m.match_date >= ? AND m.match_date < ?
"""


def unique_index(rows, key):
    result = {}
    for row in rows:
        identity = key(row)
        if identity in result:
            raise ValueError(f"Duplicate mapping key: {identity}")
        result[identity] = row
    return result


def checked_values(row, cutoff=None):
    pid = row["player_id"]
    if not re.fullmatch(r"[0-9a-f]{8}", pid):
        raise ValueError(f"Invalid Cricsheet ID: {pid}")
    style, arm, subtype = (row.get(k) for k in ("style", "arm", "subtype"))
    source_date, source_url, note = (row.get(k) for k in ("source_date", "source_url", "note"))
    if style not in {"pace", "spin", "unknown"} or arm not in {None, "left", "right"}:
        raise ValueError(f"Invalid label: {pid}")
    if subtype and (style, arm, subtype) not in {
        ("pace", "left", "left-arm pace"), ("pace", "right", "right-arm pace"),
        ("spin", "right", "leg spin"), ("spin", "right", "off spin"),
        ("spin", "left", "left-arm orthodox"), ("spin", "left", "left-arm wrist spin"),
    }:
        raise ValueError(f"Inconsistent subtype: {pid}")
    if bool(source_date) != bool(source_url) or (source_url and not source_url.startswith("https://")):
        raise ValueError(f"Invalid provenance: {pid}")
    if source_date:
        parsed = date.fromisoformat(source_date)
        if parsed.isoformat() != source_date or source_date >= END:
            raise ValueError(f"Outside evidence window: {pid}")
        # The audit's MediaWiki checks use exact UTC timestamps; manual dates
        # have day precision and must be strictly earlier than the cutoff day.
        stamp = row.get("source_timestamp")
        if stamp:
            if (not stamp.endswith("Z") or stamp[:10] != source_date
                    or datetime.fromisoformat(stamp).utcoffset().total_seconds() != 0):
                raise ValueError(f"Invalid source timestamp: {pid}")
        if cutoff and source_date >= cutoff:
            raise ValueError(f"Evidence is not before the cutoff: {pid}")
    if style == "unknown":
        if arm or subtype or not note:
            raise ValueError(f"Unknown requires a reason and no optional style: {pid}")
    elif not source_date:
        raise ValueError(f"Missing dated evidence: {pid}")
    return style, arm, subtype, source_date, source_url, note


def load_mapping(db, mapping):
    """Validate the full bundle before atomically replacing the two tables."""
    retro = unique_index(mapping["retrospective"], lambda row: row["player_id"])
    early = unique_index(mapping["preseason"], lambda row: (row["player_id"], row["season"]))
    starts = dict(db.execute("""
        SELECT CAST(substr(match_date, 1, 4) AS INTEGER), MIN(match_date)
        FROM matches WHERE match_date >= ? AND match_date < ? GROUP BY 1
    """, (START, END)))
    cohort = set(db.execute("""
        SELECT DISTINCT d.bowler_id, CAST(substr(m.match_date,1,4) AS INTEGER)
    """ + BASE, (START, END)))
    players = {pid for pid, _ in cohort}
    seed_version = mapping.get("seed_version")
    if seed_version == PUBLIC_SEED_V1:
        if retro.keys() - players or early.keys() - cohort:
            raise ValueError("Public seed contains keys outside the development database")
        for row in (*retro.values(), *early.values()):
            if row.get("style") not in {"pace", "spin"} or not re.fullmatch(
                r"https://en\.wikipedia\.org/w/index\.php\?oldid=[0-9]+",
                row.get("source_url") or "",
            ):
                raise ValueError("Public seed v1 requires a dated Wikipedia revision and a broad label")
        for pid in players - retro.keys():
            retro[pid] = public_unknown(pid)
        for pid, year in cohort - early.keys():
            early[pid, year] = public_unknown(pid)
    elif seed_version is not None:
        raise ValueError(f"Unsupported bowling-style seed version: {seed_version}")
    elif set(retro) != players or set(early) != cohort:
        raise ValueError("Mapping IDs and seasons must exactly match development bowling records")

    retro_rows = [(pid, *checked_values(row)) for pid, row in retro.items()]
    early_rows = [(pid, year, starts[year], *checked_values(row, starts[year]))
                  for (pid, year), row in early.items()]

    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(SQL.read_text(encoding="ascii"))
    with db:
        db.execute(f"DELETE FROM {EARLY}")
        db.execute(f"DELETE FROM {RETRO}")
        db.executemany(f"INSERT INTO {RETRO} VALUES (?, ?, ?, ?, ?, ?, ?)", retro_rows)
        db.executemany(f"INSERT INTO {EARLY} VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", early_rows)


def public_unknown(player_id):
    return {
        "player_id": player_id,
        "style": "unknown",
        "note": "No applicable evidence included in public seed v1",
    }


def coverage(db):
    return db.execute("""
        WITH joined AS (
            SELECT substr(m.match_date,1,4) AS season, r.style AS retrospective,
                p.style AS preseason,
                COALESCE(json_extract(m.outcome_json,'$.result'),'') <> 'no result'
                AND i.super_over = 0 AND m.scheduled_overs >= 20
                AND COALESCE(json_extract(i.target_json,'$.overs'),20) >= 20
                AND NOT(d.innings_number = 1 AND d.match_id IN ('1136566','1136592','1426298'))
                  AS eligible
            FROM deliveries d JOIN matches m USING (match_id)
            JOIN innings i USING (match_id, innings_number)
            LEFT JOIN bowling_styles_retrospective r ON r.player_id = d.bowler_id
            LEFT JOIN bowling_styles_preseason p ON p.player_id = d.bowler_id
              AND p.season = CAST(substr(m.match_date,1,4) AS INTEGER)
            WHERE m.match_date >= ? AND m.match_date < ?
        )
        SELECT season, COUNT(*), SUM(eligible),
            SUM(COALESCE(retrospective IN ('pace','spin'),0)),
            SUM(eligible AND COALESCE(retrospective IN ('pace','spin'),0)),
            SUM(eligible AND COALESCE(preseason IN ('pace','spin'),0))
        FROM joined GROUP BY season ORDER BY season
    """, (START, END)).fetchall()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=Path("data/development.sqlite"))
    parser.add_argument("--mapping", type=Path, default=Path("data/restricted/e008/bowling_mapping.json"))
    args = parser.parse_args()
    mapping = json.loads(args.mapping.read_text(encoding="utf-8"))
    with closing(sqlite3.connect(args.database.resolve().as_uri() + "?mode=rw", uri=True)) as db:
        load_mapping(db, mapping)
        seasons = coverage(db)
    print("season,raw,eligible,raw_retrospective,eligible_retrospective,eligible_preseason")
    for row in seasons:
        print(*row, sep=",")
    print("overall", *(sum(row[i] for row in seasons) for i in range(1, 6)), sep=",")


if __name__ == "__main__":
    main()
