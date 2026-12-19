"""Load one development-period Cricsheet IPL JSON file into SQLite."""

import argparse
from contextlib import closing
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sqlite3


SCHEMA_PATH = Path(__file__).resolve().parents[1] / "sql" / "schema.sql"


class NoPlayMatch(ValueError):
    """A source file explicitly reports no result and contains no deliveries."""


def player_id(registry, name):
    """Resolve the name used in this match to Cricsheet's stable ID."""
    identifier = registry.get(name)
    if not isinstance(identifier, str) or not identifier.strip():
        raise ValueError(f"No registry ID for {name!r}")
    return identifier


def insert_delivery(connection, registry, match_id, innings_number, over_number, position, ball):
    # Wides can repeat a displayed ball number; the list position cannot.
    delivery_id = f"{match_id}:{innings_number}:{over_number}:{position}"
    runs = ball["runs"]
    batter_runs, extras_runs, total_runs = (runs[key] for key in ("batter", "extras", "total"))
    extras = ball.get("extras", {})
    if any(type(value) is not int or value < 0 for value in (
        batter_runs, extras_runs, total_runs, *extras.values()
    )):
        raise ValueError(f"{delivery_id}: runs must be nonnegative integers")
    if sum(extras.values()) != extras_runs or batter_runs + extras_runs != total_runs:
        raise ValueError(f"{delivery_id}: runs and extras do not add up")

    connection.execute(
        """INSERT INTO deliveries (
            delivery_id, match_id, innings_number, over_number, delivery_position,
            actual_delivery, batter_id, bowler_id, non_striker_id,
            batter_runs, extras_runs, total_runs, extras_json, non_boundary
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (delivery_id, match_id, innings_number, over_number, position, ball["actual_delivery"],
         player_id(registry, ball["batter"]), player_id(registry, ball["bowler"]),
         player_id(registry, ball["non_striker"]), batter_runs, extras_runs, total_runs,
         json.dumps(extras), int(runs.get("non_boundary", False))),
    )
    connection.executemany(
        "INSERT INTO wickets (delivery_id, wicket_position, player_out_id, kind) VALUES (?, ?, ?, ?)",
        (
            (delivery_id, wicket_position, player_id(registry, wicket["player_out"]), wicket["kind"])
            for wicket_position, wicket in enumerate(ball.get("wickets", []), start=1)
        ),
    )


def ingest_match(source: Path, database: Path, *, skip_identical: bool = False) -> int | None:
    """Import one match atomically; return its delivery count or None for an identical rerun."""
    if not source.stem.isascii() or not source.stem.isdecimal():
        raise ValueError("Expected a numeric Cricsheet match filename")
    if source.resolve() == database.resolve():
        raise ValueError("Input JSON and output database must be different files")

    raw = source.read_bytes()
    match = json.loads(raw)
    info = match["info"]
    if info["event"]["name"] != "Indian Premier League":
        raise ValueError("Expected an Indian Premier League match")
    dates = [date.fromisoformat(value) for value in info["dates"]]
    season = str(info["season"])
    if (not dates or any(not 2018 <= value.year <= 2024 for value in dates)
            or not 2018 <= int(season.split("/")[0]) <= 2024):
        raise ValueError("Only 2018–2024 development matches are allowed")

    innings_rows = match.get("innings")
    if str(info["outcome"].get("result", "")).lower() == "no result" and not any(
        over["deliveries"] for innings in (innings_rows or []) for over in innings.get("overs", [])
    ):
        raise NoPlayMatch("Source reports no result and records no deliveries")
    if not innings_rows:
        raise ValueError("Expected at least one innings")

    team_one, team_two = info["teams"]
    registry = info["registry"]["people"]
    player_rows = [
        (player_id(registry, name), name)
        for names in info["players"].values()
        for name in names
    ]
    match_id = source.stem
    source_checksum = sha256(raw).hexdigest()
    delivery_count = 0
    with closing(sqlite3.connect(database)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        # The transaction commits all match rows together or rolls them all back.
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            previous = connection.execute(
                "SELECT source_sha256 FROM matches WHERE match_id = ?", (match_id,)
            ).fetchone()
            if previous is not None:
                if previous[0] != source_checksum:
                    raise ValueError(f"Match {match_id} has a different checksum; not overwritten")
                if skip_identical:
                    return None
                raise ValueError(f"Match {match_id} is already in the database")
            connection.execute(
                """INSERT INTO matches (
                    match_id, season, match_date, team_one, team_two, scheduled_overs,
                    outcome_json, source_sha256
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (match_id, season, dates[0].isoformat(), team_one, team_two, info["overs"],
                 json.dumps(info["outcome"]), source_checksum),
            )
            connection.executemany(
                """INSERT INTO players (player_id, display_name) VALUES (?, ?)
                   ON CONFLICT (player_id) DO NOTHING""",
                player_rows,
            )
            for innings_number, innings in enumerate(innings_rows, start=1):
                if innings["team"] not in (team_one, team_two):
                    raise ValueError(f"Innings {innings_number}: unrecognized batting team")
                connection.execute(
                    """INSERT INTO innings (
                        match_id, innings_number, batting_team, super_over, target_json, penalty_runs_json
                    ) VALUES (?, ?, ?, ?, ?, ?)""",
                    (match_id, innings_number, innings["team"], int(innings.get("super_over", False)),
                     json.dumps(innings["target"]) if "target" in innings else None,
                     json.dumps(innings.get("penalty_runs", {}))),
                )
                for over in innings["overs"]:
                    for position, ball in enumerate(over["deliveries"], start=1):
                        insert_delivery(connection, registry, match_id, innings_number,
                                        over["over"], position, ball)
                        delivery_count += 1
            if not delivery_count:
                raise ValueError("Expected at least one delivery")
    return delivery_count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Path to one Cricsheet match JSON")
    parser.add_argument("database", type=Path, help="Path to a local SQLite database")
    args = parser.parse_args()
    try:
        count = ingest_match(args.source, args.database)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, sqlite3.Error) as error:
        parser.exit(1, f"Import failed: {error}\n")
    print(f"Imported {count} delivery records for match {args.source.stem}.")


if __name__ == "__main__":
    main()
