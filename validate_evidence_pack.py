
from pathlib import Path
import argparse
import csv
import hashlib
import re
import zipfile


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "docs/evidence-pack/generated_pack_manifest.csv"

# Locally configured limit, not a verified competition requirement.
MAX_ARCHIVE_BYTES = 10 * 1024 * 1024

# Exclude these files unless explicitly approved for inclusion.
PRIVACY_FLAGS = {
    "docs/evidence-pack/visual_artifacts/E005_learning_exercise_2.png"
}


def sha256_file(path):
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def sha256_stream(stream):
    digest = hashlib.sha256()
    size = 0

    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(chunk)
        size += len(chunk)

    return size, digest.hexdigest()


def safe_repo_path(relative):
    """Reject absolute paths, traversal, and paths outside the repository."""
    if not relative or "\\" in relative:
        raise ValueError(f"Invalid manifest path: {relative!r}")

    candidate_part = Path(relative)

    if candidate_part.is_absolute() or ".." in candidate_part.parts:
        raise ValueError(f"Unsafe manifest path: {relative}")

    candidate = (ROOT / candidate_part).resolve()

    if not candidate.is_relative_to(ROOT.resolve()):
        raise ValueError(f"Path outside repository: {relative}")

    return candidate


def load_manifest():
    if not MANIFEST.is_file():
        raise FileNotFoundError(f"Manifest not found: {MANIFEST}")

    entries = []
    errors = []
    seen = set()

    with MANIFEST.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        required = {"artifact", "bytes", "sha256"}

        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(
                "Manifest must contain artifact, bytes and sha256 columns."
            )

        for line_number, row in enumerate(reader, start=2):
            relative = (row.get("artifact") or "").strip()
            size_text = (row.get("bytes") or "").strip()
            expected_hash = (row.get("sha256") or "").strip().lower()

            if not relative:
                errors.append(f"Line {line_number}: empty artifact path")
                continue

            if relative in seen:
                errors.append(f"Line {line_number}: duplicate path: {relative}")
                continue

            seen.add(relative)

            try:
                safe_repo_path(relative)
            except ValueError as error:
                errors.append(f"Line {line_number}: {error}")
                continue

            if not re.fullmatch(r"[0-9a-f]{64}", expected_hash):
                errors.append(f"Line {line_number}: invalid SHA-256: {relative}")
                continue

            try:
                expected_size = int(size_text)
                if expected_size < 0:
                    raise ValueError
            except ValueError:
                errors.append(f"Line {line_number}: invalid file size: {relative}")
                continue

            entries.append({
                "artifact": relative,
                "bytes": expected_size,
                "sha256": expected_hash,
            })

    return entries, errors


def validate_files(entries):
    missing = []
    mismatches = []
    privacy_flags = []
    verified = []
    total_bytes = 0

    print("\nFILE INTEGRITY CHECK")
    print("-" * 65)

    for entry in entries:
        relative = entry["artifact"]

        try:
            path = safe_repo_path(relative)
        except ValueError:
            mismatches.append(relative)
            print(f"INVALID PATH: {relative}")
            continue

        if not path.is_file():
            missing.append(relative)
            print(f"MISSING: {relative}")
            continue

        actual_size = path.stat().st_size
        actual_hash = sha256_file(path)

        if (
            actual_size != entry["bytes"]
            or actual_hash != entry["sha256"]
        ):
            mismatches.append(relative)
            print(f"MISMATCH: {relative}")
            print(f"  Expected bytes: {entry['bytes']}")
            print(f"  Actual bytes:   {actual_size}")
            print(f"  Expected hash:  {entry['sha256']}")
            print(f"  Actual hash:    {actual_hash}")
            continue

        verified.append(relative)
        total_bytes += actual_size
        print(f"OK: {relative}")

        if relative in PRIVACY_FLAGS:
            privacy_flags.append(relative)

    return {
        "verified": verified,
        "missing": missing,
        "mismatches": mismatches,
        "privacy_flags": privacy_flags,
        "total_bytes": total_bytes,
    }


def validate_archive(archive_path, expected_entries=None):
    archive_path = archive_path.resolve()

    if not archive_path.is_file():
        raise FileNotFoundError(f"Archive not found: {archive_path}")

    archive_size = archive_path.stat().st_size

    print("\nARCHIVE CHECK")
    print("-" * 65)
    print(f"Archive: {archive_path}")
    print(f"Archive size: {archive_size:,} bytes")
    print(f"Configured local limit: {MAX_ARCHIVE_BYTES:,} bytes")

    errors = []

    if archive_size > MAX_ARCHIVE_BYTES:
        errors.append("Archive exceeds the configured local size limit.")

    with zipfile.ZipFile(archive_path, "r") as archive:
        bad_member = archive.testzip()

        if bad_member:
            errors.append(f"ZIP integrity failure: {bad_member}")
        else:
            print("ZIP CRC/integrity: PASSED")

        names = archive.namelist()

        if len(names) != len(set(names)):
            errors.append("Archive contains duplicate file names.")

        if expected_entries is not None:
            expected = {
                entry["artifact"]: entry
                for entry in expected_entries
            }
            actual = set(names)

            missing = set(expected) - actual
            unexpected = actual - set(expected)

            if missing:
                errors.append(
                    f"Archive missing {len(missing)} expected file(s)."
                )

            if unexpected:
                errors.append(
                    f"Archive contains {len(unexpected)} unexpected file(s)."
                )

            if not missing and not unexpected:
                print("Archive filenames: MATCH MANIFEST SELECTION")

                for name, entry in expected.items():
                    info = archive.getinfo(name)

                    if info.file_size != entry["bytes"]:
                        errors.append(f"ZIP size mismatch: {name}")
                        continue

                    with archive.open(name, "r") as member:
                        actual_size, actual_hash = sha256_stream(member)

                    if (
                        actual_size != entry["bytes"]
                        or actual_hash != entry["sha256"]
                    ):
                        errors.append(f"ZIP SHA-256 mismatch: {name}")
                    else:
                        print(f"ZIP HASH OK: {name}")

                if not errors:
                    print("Archive contents: SIZE AND SHA-256 MATCH")

    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return False

    print("Archive size check: PASSED")
    return True


def build_archive(entries, output_path, include_flagged=False):
    flagged = [
        entry["artifact"]
        for entry in entries
        if entry["artifact"] in PRIVACY_FLAGS
    ]

    if flagged and include_flagged:
        print("\nWARNING: Privacy-flagged files are being included.")
    elif flagged:
        print("\nPrivacy-flagged files will be excluded from the ZIP.")

    selected = [
        entry for entry in entries
        if include_flagged or entry["artifact"] not in PRIVACY_FLAGS
    ]

    output_path = output_path.resolve()

    if output_path == MANIFEST.resolve():
        raise ValueError("Archive cannot overwrite the manifest.")

    if output_path == ROOT.resolve() or output_path.is_dir():
        raise ValueError("Archive output must be a file path.")

    if output_path.is_relative_to(ROOT / "docs/evidence-pack"):
        raise ValueError(
            "Archive cannot be created inside the evidence-pack directory."
        )

    print("\nBUILDING SUBMISSION ARCHIVE")
    print("-" * 65)

    with zipfile.ZipFile(
        output_path,
        mode="w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=9,
    ) as archive:
        for entry in selected:
            path = safe_repo_path(entry["artifact"])

            if not path.is_file():
                raise FileNotFoundError(
                    f"Cannot archive missing file: {entry['artifact']}"
                )

            if (
                path.stat().st_size != entry["bytes"]
                or sha256_file(path) != entry["sha256"]
            ):
                raise ValueError(
                    f"Refusing to archive unverified file: {entry['artifact']}"
                )

            archive.write(path, arcname=entry["artifact"])
            print(f"ADDED: {entry['artifact']}")

    return validate_archive(output_path, selected)


def main():
    parser = argparse.ArgumentParser(
        description="Validate Matchup Room evidence pack and submission ZIP."
    )

    parser.add_argument(
        "--archive",
        type=Path,
        help="Validate an existing ZIP against the manifest selection."
    )

    parser.add_argument(
        "--build-archive",
        type=Path,
        help="Build a ZIP archive from verified manifest files."
    )

    parser.add_argument(
        "--include-privacy-flagged",
        action="store_true",
        help="Explicitly include files flagged for privacy review."
    )

    args = parser.parse_args()

    if args.archive and args.build_archive:
        parser.error("Choose either --archive or --build-archive, not both.")

    if args.include_privacy_flagged and not (
        args.build_archive or args.archive
    ):
        parser.error(
            "--include-privacy-flagged requires --build-archive or --archive."
        )

    print("=" * 65)
    print("MATCHUP ROOM - EVIDENCE PACK VALIDATION")
    print("=" * 65)

    try:
        entries, manifest_errors = load_manifest()

        for error in manifest_errors:
            print(f"MANIFEST ERROR: {error}")

        if manifest_errors:
            print("\nRESULT: MANIFEST VALIDATION FAILED")
            return 1

        results = validate_files(entries)

        print("\n" + "=" * 65)
        print("VALIDATION SUMMARY")
        print("=" * 65)
        print(f"Manifest entries: {len(entries)}")
        print(f"Verified:         {len(results['verified'])}")
        print(f"Missing:          {len(results['missing'])}")
        print(f"Mismatches:       {len(results['mismatches'])}")
        print(f"Listed file size: {results['total_bytes']:,} bytes")

        if results["privacy_flags"]:
            print("\nPRIVACY REVIEW REQUIRED:")
            for item in results["privacy_flags"]:
                print(f" - {item}")

        if results["missing"] or results["mismatches"]:
            print("\nRESULT: INTEGRITY VALIDATION FAILED")
            return 1

        print("\nFILE INTEGRITY: PASSED")
        print("NOTE: The manifest does not hash itself.")

        if args.build_archive:
            archive_ok = build_archive(
                entries,
                args.build_archive,
                include_flagged=args.include_privacy_flagged,
            )

            if not archive_ok:
                return 1

        elif args.archive:
            expected_entries = [
                entry for entry in entries
                if (
                    args.include_privacy_flagged
                    or entry["artifact"] not in PRIVACY_FLAGS
                )
            ]

            archive_ok = validate_archive(
                args.archive,
                expected_entries
            )

            if not archive_ok:
                return 1

        if results["privacy_flags"]:
            print("\nRESULT: INTEGRITY PASSED, PRIVACY REVIEW PENDING")
        else:
            print("\nRESULT: INTEGRITY PASSED")

        return 0

    except (OSError, ValueError, zipfile.BadZipFile) as error:
        print(f"\nERROR: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
