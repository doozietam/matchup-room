"""Install the pinned public development bundle without writing owner data."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
from stat import S_IFMT, S_IFREG
from tempfile import TemporaryDirectory, gettempdir
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

from app.data import read_backtest
from src.backtest import report_identity
from src.matchup_metrics import ROOT


MANIFEST = ROOT / "releases" / "development-v1.json"
RELEASE_URL = "https://github.com/doozietam/matchup-room/releases/download/v1.0.0/matchup-room-development-v1.zip"
CACHE = Path(gettempdir()) / "matchup-room-release"
DATABASE = "development.sqlite"
REPORT = "development_backtest.json"
MEMBERS = {DATABASE, REPORT, "NOTICE.txt"}


def read_manifest(path):
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(manifest, dict) or manifest.get("version") != 1
            or manifest.get("url") != RELEASE_URL or not isinstance(manifest.get("files"), dict)
            or manifest["files"].keys() != MEMBERS):
        raise ValueError("Invalid pinned development release manifest.")
    for record in (manifest.get("bundle"), *manifest["files"].values()):
        if (not isinstance(record, dict) or type(record.get("size")) is not int or record["size"] <= 0
                or not re.fullmatch(r"[0-9a-f]{64}", str(record.get("sha256")))):
            raise ValueError("Invalid size or SHA-256 in the release manifest.")
    return manifest


def verified_bytes(stream, record, label):
    contents = stream.read(record["size"] + 1)
    if len(contents) != record["size"] or sha256(contents).hexdigest() != record["sha256"]:
        raise ValueError(f"{label} does not match the pinned release size or checksum.")
    return contents


def verify_install(directory, manifest):
    if directory.is_symlink() or {path.name for path in directory.iterdir()} != MEMBERS:
        raise ValueError("The release directory has unexpected or missing files.")
    for name, record in manifest["files"].items():
        path = directory / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Invalid cached release file: {name}.")
        with path.open("rb") as stream:
            verified_bytes(stream, record, name)
    database, report = directory / DATABASE, directory / REPORT
    identity = report_identity(database)
    if identity != manifest.get("report_provenance"):
        raise ValueError("The release provenance does not match this checkout's code or public seed.")
    read_backtest(report, identity)
    return database, report


def unpack_verified(contents, directory, manifest):
    try:
        with ZipFile(BytesIO(contents)) as archive:
            members = archive.infolist()
            if len(members) != len(MEMBERS) or {entry.filename for entry in members} != MEMBERS:
                raise ValueError("The release ZIP has unexpected, duplicate, unsafe, or missing entries.")
            for entry in members:
                name = entry.filename
                record = manifest["files"][name]
                if (entry.is_dir() or S_IFMT(entry.external_attr >> 16) not in {0, S_IFREG}
                        or entry.file_size != record["size"]):
                    raise ValueError(f"Invalid release ZIP entry: {name}.")
                with archive.open(entry) as stream:
                    (directory / name).write_bytes(verified_bytes(stream, record, name))
    except (BadZipFile, NotImplementedError, RuntimeError) as exc:
        raise ValueError("The development release ZIP is corrupt or unsupported.") from exc


def install_bundle(bundle=None, *, manifest_path=MANIFEST, cache=CACHE):
    """Verify local ZIP or pinned download, then install to a content-addressed cache."""
    manifest = read_manifest(manifest_path)
    record = manifest["bundle"]
    cache_path = cache / record["sha256"]
    if bundle is not None:  # An explicit ZIP must be verified, even on a cache hit.
        with bundle.open("rb") as stream:
            contents = verified_bytes(stream, record, "Local release ZIP")
    if cache_path.exists() or cache_path.is_symlink():
        return verify_install(cache_path, manifest)
    if bundle is None:
        with urlopen(manifest["url"], timeout=30) as stream:
            contents = verified_bytes(stream, record, "Downloaded release ZIP")

    cache.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".incoming-", dir=cache) as staging:
        incoming = Path(staging) / "bundle"
        incoming.mkdir()
        unpack_verified(contents, incoming, manifest)
        verify_install(incoming, manifest)
        try:
            incoming.rename(cache_path)
        except OSError:
            if not cache_path.is_dir():
                raise
            # A concurrent successful install may win; verify it rather than replace it.
    return verify_install(cache_path, manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, help="local ZIP; otherwise use the pinned release asset")
    parser.add_argument("--cache", type=Path, default=Path(os.environ.get("MATCHUP_ROOM_RELEASE_CACHE", CACHE)))
    args = parser.parse_args()
    try:
        database, report = install_bundle(args.bundle, cache=args.cache)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Development release unavailable: {exc}\n")
    print(f"Verified database: {database}\nVerified report: {report}")


if __name__ == "__main__":
    main()
