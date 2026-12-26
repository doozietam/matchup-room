"""Package an isolated audited development build after comparing every E011 row."""

import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
import sqlite3
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from app.data import read_backtest
from src.backtest import report_identity, run_backtest
from src.ingest_development import ARCHIVE_SHA256
from src.matchup_metrics import ROOT, SEED_SHA256, connect_metrics
from src.release_bundle import DATABASE, REPORT, RELEASE_URL


FREEZE = "0cf2f8431990e332b17f8e3c33b7b3598ce420a6"
MATCH_COUNTS = {2018: 60, 2019: 60, 2020: 60, 2021: 60, 2022: 74, 2023: 74, 2024: 71}
TABLES = {"matches", "innings", "deliveries", "players", "wickets"}
ATTRIBUTION = (
    "Contains information from Cricsheet's Men's IPL JSON (2018–2024), "
    "made available under the Open Data Commons Attribution License 1.0.",
    "https://cricsheet.org/",
    "https://opendatacommons.org/licenses/by/1-0/",
)


def describe(contents):
    return {"size": len(contents), "sha256": sha256(contents).hexdigest()}


def verify_database(database, *, release=False):
    if any(database.with_name(database.name + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
        raise ValueError("Close and finalise the release database before packaging it.")
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        tables = {name for (name,) in db.execute("SELECT name FROM sqlite_schema WHERE type = 'table'")}
        expected_tables = TABLES | {"release_attribution"} if release else TABLES
        if tables != expected_tables:
            raise ValueError("Unexpected database tables; use a clean ingest with no persisted styles.")
        if release and db.execute("SELECT * FROM release_attribution").fetchall() != [ATTRIBUTION]:
            raise ValueError("Release database attribution does not match the approved notice.")
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)] or db.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("Database integrity or foreign keys failed verification.")
        counts = dict(db.execute("SELECT CAST(substr(match_date,1,4) AS INTEGER), count(*) FROM matches GROUP BY 1"))
        dates = db.execute("SELECT min(match_date), max(match_date) FROM matches").fetchone()
        if counts != MATCH_COUNTS or dates != ("2018-04-07", "2024-05-26"):
            raise ValueError("Database years or match counts differ from the audited development build.")
        return counts


def build_release_members(database, approved_rows):
    with TemporaryDirectory(prefix="matchup-room-release-build-") as staging:
        release_db = Path(staging) / DATABASE
        copyfile(database, release_db)
        with closing(sqlite3.connect(release_db)) as db, db:
            db.execute("""CREATE TABLE release_attribution (
                attribution TEXT NOT NULL, source_url TEXT NOT NULL, licence_uri TEXT NOT NULL
            )""")
            db.execute("INSERT INTO release_attribution VALUES (?, ?, ?)", ATTRIBUTION)
        counts = verify_database(release_db, release=True)
        identity = report_identity(release_db)
        with closing(connect_metrics(release_db)) as db:
            rows = run_backtest(db)["summary"]
        if rows != approved_rows:
            raise ValueError("The attributed database backtest differs from the approved E011 summary.")
        payload = json.dumps({"summary": rows, "provenance": identity}, indent=2) + "\n"
        members = {
            DATABASE: release_db.read_bytes(),
            REPORT: payload.encode("utf-8"),
            "NOTICE.txt": (ROOT / "releases/NOTICE.txt").read_text(encoding="utf-8").encode("utf-8"),
        }
    return counts, identity, members


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", required=True, type=Path, help="isolated source checkout after development ingest and backtest")
    parser.add_argument("--reference", required=True, type=Path, help="approved E011 summary JSON used only for comparison")
    parser.add_argument("--source-revision", required=True, help="commit used for the isolated analytical source export")
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    data = args.build / "data"
    database, report = data / DATABASE, data / "reports" / REPORT
    ingest = json.loads((data / "raw/development/report-through-2024.json").read_text(encoding="utf-8"))
    if ({row["year"]: row.get("sha256") for row in ingest["archives"]} != ARCHIVE_SHA256
            or ingest["foreign_key_violations"] != []
            or any("archive_error" in row for row in ingest["archives"])
            or any(file["status"] not in {"imported", "unchanged"} for row in ingest["archives"] for file in row["files"])):
        raise ValueError("Ingest report does not describe seven successful pinned archive imports.")
    verify_database(database)
    rows = read_backtest(report, report_identity(database))
    if rows != json.loads(args.reference.read_text(encoding="utf-8"))["summary"]:
        raise ValueError("The regenerated backtest differs from the approved E011 summary.")

    counts, identity, members = build_release_members(database, rows)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    output = args.output_dir / "matchup-room-development-v1.zip"
    with ZipFile(output, "x", compression=ZIP_DEFLATED) as bundle:
        for name, contents in members.items():
            entry = ZipInfo(name)  # Fixed timestamp; no build path or user metadata in the ZIP.
            bundle.writestr(entry, contents, compress_type=ZIP_DEFLATED)
    manifest = {"version": 1, "url": RELEASE_URL, "source_revision": args.source_revision,
                "methodology_freeze": FREEZE, "archive_sha256": ARCHIVE_SHA256,
                "public_seed_sha256": SEED_SHA256, "match_counts": counts, "summary_rows": len(rows),
                "report_provenance": identity, "bundle": describe(output.read_bytes()),
                "files": {name: describe(contents) for name, contents in members.items()}}
    with (args.output_dir / "development-v1.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(manifest, stream, indent=2)
        stream.write("\n")
    print(f"Verified {sum(counts.values())} matches and {len(rows)} exact E011 rows; packaged {output.name}.")


if __name__ == "__main__":
    main()
