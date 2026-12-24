"""Query E009 matchup metrics using the pinned public seed, never a stored mapping."""

import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from src.map_bowling_styles import PUBLIC_SEED_V1, checked_values


ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "seeds" / "bowling_styles.v1.json"
SEED_SHA256 = "e964dd6763fcc8565153a9c7311c6d35b2e67018b3041bf2557944ea15be3607"
MODES = ("retrospective", "preseason")


def install_metrics(db, seed):
    """Install connection-local SQL views and validated public lookups."""
    if seed.get("seed_version") != PUBLIC_SEED_V1:
        raise ValueError("E009 requires public bowling-style seed v1")
    values = []
    for section in ("retrospective", "preseason"):
        for row in seed[section]:
            style, _, _, source_date, _, _ = checked_values(row)
            season = row["season"] if section == "preseason" else 0
            values.append((row["player_id"], season, style, source_date))

    db.execute("""
        CREATE TEMP TABLE matchup_public_styles (
            player_id TEXT NOT NULL,
            season INTEGER NOT NULL CHECK (season = 0 OR season BETWEEN 2018 AND 2024),
            style TEXT NOT NULL CHECK (style IN ('pace', 'spin')),
            source_date TEXT NOT NULL,
            PRIMARY KEY (player_id, season)
        ) WITHOUT ROWID
    """)
    db.executemany("INSERT INTO matchup_public_styles VALUES (?, ?, ?, ?)", values)
    db.executescript((ROOT / "sql" / "matchup_metrics.sql").read_text(encoding="ascii"))


def connect_metrics(database):
    """Open the development database read-only and ignore its stored style tables."""
    contents = SEED.read_bytes()
    if sha256(contents).hexdigest() != SEED_SHA256:
        raise ValueError("Public seed v1 checksum mismatch")
    db = sqlite3.connect(Path(database).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        db.row_factory = sqlite3.Row
        install_metrics(db, json.loads(contents))
    except BaseException:
        db.close()
        raise
    return db


def summarize(db, batter_id, *, mode="retrospective", first_season=2018, last_season=2024):
    if mode not in MODES or not 2018 <= first_season <= last_season <= 2024:
        raise ValueError("Choose a valid mapping mode and a season window within 2018-2024")
    sql = (ROOT / "sql" / "matchup_summary.sql").read_text(encoding="ascii")
    return db.execute(sql, {
        "batter_id": batter_id, "mode": mode,
        "first_season": first_season, "last_season": last_season,
    }).fetchall()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batter_id", help="Cricsheet player ID")
    parser.add_argument("--database", type=Path, default=ROOT / "data" / "development.sqlite")
    parser.add_argument("--mode", choices=MODES, default="retrospective")
    parser.add_argument("--first-season", type=int, default=2018)
    parser.add_argument("--last-season", type=int, default=2024)
    args = parser.parse_args()
    with closing(connect_metrics(args.database)) as db:
        results = summarize(db, args.batter_id, mode=args.mode,
                            first_season=args.first_season, last_season=args.last_season)
    print(json.dumps([dict(row) for row in results], indent=2))


if __name__ == "__main__":
    main()
