"""Build a local IPL development database from Cricsheet's 2018–2024 archives."""

import argparse
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sqlite3
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

from src.ingest_match import NoPlayMatch, ingest_match


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_SHA256 = {
    2018: "b27bf64f613a6e39385bcb823323667737209864aa368cd5750f36f429980e74",
    2019: "4ecf77a21d1fa36b37c13011ac2b5c3a1cf4731aa9bc4a53af14d048fd8436ba",
    2020: "42ccbacb788bb82466cfbaa883d116f62440b145d5c8f2020db1b2cb4f59ed01",
    2021: "84b5d7c9d6212b2af5f4b8861710ae826b69c89c3756d0a0612f34f3ea81b841",
    2022: "1a3b94fc32d6ea4e13811b0846283e551699db6bbac550d4fe130be46c5ce2cb",
    2023: "cf6c36f77af7ad687c4d452cd62c8c37597c45752a12055c9a66c4ef263044ad",
    2024: "f3b8129074c629fd83388dca1e56a6020fdcc998e9ad074ecbc0dc4875310414",
}
DEVELOPMENT_YEARS = range(2018, 2025)
RAW_DIR = ROOT / "data" / "raw" / "development"
DATABASE = ROOT / "data" / "development.sqlite"
IPL_INDEX_ROW = re.compile(r"^(\d{4})-\d{2}-\d{2} - club - IPL - male - ([0-9]+) - ")
FILE_ERRORS = (OSError, ValueError, KeyError, TypeError, AttributeError, sqlite3.Error, BadZipFile)


def check_archive(year, contents):
    observed = sha256(contents).hexdigest()
    expected = ARCHIVE_SHA256[year]
    if observed != expected:
        raise ValueError(f"{year} development archive checksum mismatch: expected {expected}, found {observed}. "
                         "Use the audited archive; this build does not accept a replacement snapshot.")
    return observed


def download_archive(year, raw_dir):
    if year not in DEVELOPMENT_YEARS:
        raise ValueError("Archive year must be within 2018–2024")
    filename = f"{year}_male_json.zip"
    url = f"https://cricsheet.org/downloads/{filename}"
    path = raw_dir / filename
    if path.exists():
        digest = check_archive(year, path.read_bytes())
    else:
        with urlopen(url, timeout=60) as response:
            contents = response.read()
        digest = check_archive(year, contents)
        with path.open("xb") as archive_file:
            archive_file.write(contents)
    return path, {
        "url": url,
        "sha256": digest,
        "archive_file_time_utc": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(),
    }


def selected_match_ids(archive, year):
    """Use the ZIP's own index; don't extract non-IPL records."""
    index = archive.read("README.txt").decode("utf-8-sig")
    match_ids = []
    seen = set()
    for line in index.splitlines():
        if " - club - IPL - male - " not in line:
            continue
        match = IPL_INDEX_ROW.match(line)
        if match is None or int(match[1]) != year:
            raise ValueError(f"Unexpected IPL index row for {year}: {line!r}")
        match_id = match[2]
        if match_id in seen:
            raise ValueError(f"Duplicate match ID in archive index: {match_id}")
        seen.add(match_id)
        match_ids.append(match_id)
    if not match_ids:
        raise ValueError(f"No IPL matches found in {year} archive index")
    return sorted(match_ids, key=int)


def import_selected_match(archive, match_id, destination, database):
    filename = f"{match_id}.json"
    if archive.namelist().count(filename) != 1:
        raise ValueError(f"Expected exactly one archive entry for {filename}")
    contents = archive.read(filename)
    path = destination / filename
    if path.exists():
        if path.read_bytes() != contents:
            raise ValueError("Extracted JSON differs from the archive; not overwritten")
    else:
        with path.open("xb") as match_file:
            match_file.write(contents)
    deliveries = ingest_match(path, database, skip_identical=True)
    return ("unchanged", None) if deliveries is None else ("imported", deliveries)


def build_development(years, raw_dir, database):
    raw_dir.mkdir(parents=True, exist_ok=True)
    reports = []
    archives = []
    for year in years:
        report = {"year": year, "files": []}
        reports.append(report)
        try:
            path, provenance = download_archive(year, raw_dir)
            report.update(provenance)
            archives.append((report, path))
        except FILE_ERRORS as error:
            report["archive_error"] = str(error)
    if len(archives) != len(reports):
        return reports  # Do not start a build with an unverified input year.

    for report, path in archives:
        year = report["year"]
        try:
            contents = path.read_bytes()
            check_archive(year, contents)
            destination = raw_dir / str(year)
            destination.mkdir(exist_ok=True)
            with ZipFile(BytesIO(contents)) as archive:
                for match_id in selected_match_ids(archive, year):
                    result = {"match_id": match_id}
                    report["files"].append(result)
                    try:
                        status, count = import_selected_match(archive, match_id, destination, database)
                        result.update(status=status, delivery_records=count)
                    except NoPlayMatch as error:
                        result.update(status="excluded_no_play", reason=str(error))
                    except FILE_ERRORS as error:
                        result.update(status="failed", reason=str(error))
        except FILE_ERRORS as error:
            report["archive_error"] = str(error)
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--through", type=int, choices=DEVELOPMENT_YEARS, default=2024,
                        help="last year to include; use 2018 for the pilot")
    args = parser.parse_args()
    reports = build_development(range(2018, args.through + 1), RAW_DIR, DATABASE)
    problems = False
    for report in reports:
        counts = Counter(result["status"] for result in report["files"])
        print(f'{report["year"]}: selected {len(report["files"])}, {dict(sorted(counts.items()))}')
        if "archive_error" in report:
            print(f'  Archive error: {report["archive_error"]}')
            problems = True
        if counts["failed"]:
            problems = True
    if DATABASE.exists():
        with closing(sqlite3.connect(DATABASE)) as connection:
            foreign_key_violations = connection.execute("PRAGMA foreign_key_check").fetchall()
        problems |= bool(foreign_key_violations)
    else:
        foreign_key_violations = None
        problems = True
    report_path = RAW_DIR / f"report-through-{args.through}.json"
    report_path.write_text(json.dumps({
        "archives": reports,
        "foreign_key_violations": foreign_key_violations,
    }, indent=2) + "\n", encoding="utf-8")
    print(f"Per-file report: {report_path.relative_to(ROOT)}")
    return int(problems)


if __name__ == "__main__":
    raise SystemExit(main())
