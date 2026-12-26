import json
import sqlite3
from contextlib import closing
from functools import partial
from pathlib import Path
from unittest.mock import Mock
from zipfile import ZipFile

import pytest
from streamlit.testing.v1 import AppTest

from app import data
from src import package_release, release_bundle
from src.backtest import TEST_SEASONS, report_identity, run_backtest, summarize_fold
from src.matchup_metrics import ROOT
from src.package_release import describe


@pytest.fixture
def release(tmp_path):
    database = tmp_path / "source.sqlite"
    database.write_bytes(b"synthetic database snapshot")
    identity = report_identity(database)
    summary = [row for season in (None, *TEST_SEASONS) for row in summarize_fold([], season)]
    return identity, {
        release_bundle.DATABASE: database.read_bytes(),
        release_bundle.REPORT: json.dumps({"provenance": identity, "summary": summary}).encode(),
        "NOTICE.txt": b"Attribution fixture",
    }


def fixture_zip(tmp_path, release, *, extra=None):
    identity, members = release
    archive = tmp_path / "bundle.zip"
    with ZipFile(archive, "w") as output:
        for name, contents in members.items():
            output.writestr(name, contents)
        if extra:
            output.writestr(extra, b"unexpected")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"version": 1, "url": release_bundle.RELEASE_URL,
                                    "report_provenance": identity, "bundle": describe(archive.read_bytes()),
                                    "files": {name: describe(value) for name, value in members.items()}}), encoding="utf-8")
    return archive, {"manifest_path": manifest, "cache": tmp_path / "release-cache"}


def test_local_install_reuses_cache_without_network_or_owner_mutation(tmp_path, release, monkeypatch):
    archive, options = fixture_zip(tmp_path, release)
    owner_db = tmp_path / "development.sqlite"
    owner_db.write_bytes(b"owner database")
    fetch = Mock(side_effect=AssertionError("Unexpected network fetch"))
    monkeypatch.setattr(release_bundle, "urlopen", fetch)
    installed = release_bundle.install_bundle(archive, **options)
    assert installed == release_bundle.install_bundle(**options)
    assert installed[0].read_bytes() == release[1][release_bundle.DATABASE]
    assert owner_db.read_bytes() == b"owner database"
    fetch.assert_not_called()
    archive.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="Local release ZIP"):
        release_bundle.install_bundle(archive, **options)


def test_remote_uses_only_pinned_url(tmp_path, release, monkeypatch):
    archive, options = fixture_zip(tmp_path, release)
    fetch = Mock(side_effect=lambda *_args, **_kwargs: archive.open("rb"))
    monkeypatch.setattr(release_bundle, "urlopen", fetch)
    assert release_bundle.install_bundle(**options) == release_bundle.install_bundle(**options)
    fetch.assert_called_once_with(release_bundle.RELEASE_URL, timeout=30)


@pytest.mark.parametrize("extra", ["../escape.txt", "/absolute.txt", "C:/owner.txt", "private.json"])
def test_rejects_unsafe_or_unexpected_members(tmp_path, release, extra):
    archive, options = fixture_zip(tmp_path, release, extra=extra)
    with pytest.raises(ValueError, match="unexpected, duplicate, unsafe"):
        release_bundle.install_bundle(archive, **options)
    assert list(options["cache"].iterdir()) == []


def test_rejects_report_provenance_mismatch_even_if_zip_hashes_match(tmp_path, release):
    identity, members = release
    report = json.loads(members[release_bundle.REPORT])
    report["provenance"]["database_sha256"] = "not the packaged database"
    members[release_bundle.REPORT] = json.dumps(report).encode()
    archive, options = fixture_zip(tmp_path, (identity, members))
    with pytest.raises(ValueError, match="stale"):
        release_bundle.install_bundle(archive, **options)
    assert list(options["cache"].iterdir()) == []


def test_missing_zip_and_corrupt_cache_do_not_fall_back(tmp_path, release, monkeypatch):
    archive, options = fixture_zip(tmp_path, release)
    fetch = Mock(side_effect=AssertionError("Unexpected fallback"))
    monkeypatch.setattr(release_bundle, "urlopen", fetch)
    with pytest.raises(FileNotFoundError):
        release_bundle.install_bundle(tmp_path / "missing.zip", **options)
    database, _ = release_bundle.install_bundle(archive, **options)
    database.write_bytes(b"corrupt cache")
    with pytest.raises(ValueError, match="checksum"):
        release_bundle.install_bundle(**options)
    assert database.read_bytes() == b"corrupt cache"
    fetch.assert_not_called()


def test_running_app_rejects_a_changed_release_cache(tmp_path, release, monkeypatch):
    archive, options = fixture_zip(tmp_path, release)
    monkeypatch.setenv("MATCHUP_ROOM_BUNDLE", str(archive))
    monkeypatch.setenv("MATCHUP_ROOM_RELEASE_CACHE", str(options["cache"]))
    monkeypatch.setattr(release_bundle, "install_bundle",
                        partial(release_bundle.install_bundle, manifest_path=options["manifest_path"]))
    monkeypatch.setattr(data, "load_setup", lambda _: (
        "2024-05-26", {"b": "Batter"}, {"Team": {"season": 2024, "batters": ["b"]}},
    ))
    ui = AppTest.from_file(str(ROOT / "app/workspace.py"), default_timeout=30).run()
    assert not ui.exception and ui.multiselect(key="batters").value == ["b"]
    installed_db = next(options["cache"].glob(f"*/{release_bundle.DATABASE}"))
    installed_db.write_bytes(b"changed after startup")
    ui.run()
    assert not ui.exception
    assert "does not match the pinned release size or checksum" in ui.warning[0].value
    assert not ui.multiselect


def test_packager_adds_and_validates_attribution_only_on_release_copy(tmp_path, monkeypatch):
    original = tmp_path / "original.sqlite"
    monkeypatch.setattr(package_release, "MATCH_COUNTS", {2018: 1, 2024: 1})
    with closing(sqlite3.connect(original)) as db, db:
        db.executescript((ROOT / "sql/schema.sql").read_text(encoding="utf-8"))
        db.executemany("INSERT INTO matches VALUES (?, ?, ?, 'A', 'B', 20, '{}', 'hash')", [
            ("first", "2018", "2018-04-07"), ("last", "2024", "2024-05-26"),
        ])
    with closing(package_release.connect_metrics(original)) as db:
        approved = run_backtest(db)["summary"]
    original_bytes = original.read_bytes()
    counts, identity, members = package_release.build_release_members(original, approved)
    assert counts == {2018: 1, 2024: 1}
    assert original.read_bytes() == original_bytes
    assert json.loads(members[release_bundle.REPORT]) == {"summary": approved, "provenance": identity}
    packaged = tmp_path / release_bundle.DATABASE
    packaged.write_bytes(members[release_bundle.DATABASE])
    assert report_identity(packaged) == identity
    assert package_release.verify_database(packaged, release=True) == counts
    with closing(sqlite3.connect(packaged)) as db, db:
        assert db.execute("SELECT * FROM release_attribution").fetchall() == [package_release.ATTRIBUTION]
        db.execute("UPDATE release_attribution SET licence_uri = 'incorrect'")
    with pytest.raises(ValueError, match="attribution"):
        package_release.verify_database(packaged, release=True)
    with closing(sqlite3.connect(packaged)) as db, db:
        db.execute("CREATE TABLE private_styles (player_id TEXT)")
    with pytest.raises(ValueError, match="Unexpected database tables"):
        package_release.verify_database(packaged, release=True)


def test_report_identity_ignores_checkout_line_endings(tmp_path, monkeypatch):
    database = tmp_path / "snapshot.sqlite"
    database.write_bytes(b"unchanged binary SQLite bytes")
    expected = report_identity(database)
    original = Path.read_bytes

    def crlf_checkout(path):
        contents = original(path)
        return contents.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n") if path.suffix in {".sql", ".py"} else contents

    monkeypatch.setattr(Path, "read_bytes", crlf_checkout)
    assert report_identity(database) == expected
