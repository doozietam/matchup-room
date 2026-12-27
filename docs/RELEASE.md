# Matchup Room v1 — runnable release and deployment

**GitHub release published and owner-verified; hosted correction pending verification.** This release uses audited 2018–2024 IPL data and public bowling-style seed v1 only. It does not evaluate the 2025–2026 hold-out. The analytical freeze is [methodology v1](METHODOLOGY_FREEZE_V1.md), commit `0cf2f8431990e332b17f8e3c33b7b3598ce420a6`.

## GitHub release

- **Tag:** `v1.0.0`
- **Title:** Matchup Room v1.0.0 — IPL Opposition Planning
- **Description:** First public application release for IPL opposition planning. Explore phase-by-bowling-type matchups with evidence and trust ratings, inspect the development backtest, and download a one-page HTML match plan. Includes descriptive batter-versus-bowler history across three phases and an optional on-screen Match Plan row, merged in [PR #1](https://github.com/doozietam/matchup-room/pull/1). Individual matchups do not generate trust ratings or recommendations and are not included in the download. Uses audited 2018–2024 Cricsheet IPL data and public bowling-style seed v1; no hold-out evaluation. See the [frozen methodology](METHODOLOGY_FREEZE_V1.md) and [data notice](../releases/NOTICE.txt).
- **Asset:** `data/reports/e016-attributed-package/matchup-room-development-v1.zip` (from the repository root), **3,811,191 bytes**. SHA-256: `424f1af670c4f00e170e8222adffafbc46589525bed8534644e2feee783d5af8`.

## Run the versioned release

Use the source ZIP or clone at tag `v1.0.0` and the matching `matchup-room-development-v1.zip` asset. The asset is separate from Git and the source ZIP. It has exactly three entries: `development.sqlite`, `development_backtest.json`, and `NOTICE.txt`. Do not extract it into your existing data directory. [The manifest](../releases/development-v1.json) records exact sizes, SHA-256 checksums, source and freeze commits and report provenance. [The notice](../releases/NOTICE.txt) gives Cricsheet and public seed attribution.

From the root of the matching source, with Python 3.14 (package installation requires access to PyPI):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
$env:MATCHUP_ROOM_BUNDLE = (Resolve-Path 'C:/path/to/matchup-room-development-v1.zip').Path
.\.venv\Scripts\python.exe -m streamlit run app/workspace.py
```

On Linux/macOS:

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
MATCHUP_ROOM_BUNDLE=/path/to/matchup-room-development-v1.zip \
  .venv/bin/python -m streamlit run app/workspace.py
```

The explicit ZIP is verified before use; an invalid one never falls back to a different dataset. You can check the ZIP without starting Streamlit: `python -m src.release_bundle --bundle <path>` using the project venv. The installer caches each verified release under the system temp directory, keyed by the ZIP checksum; use `MATCHUP_ROOM_RELEASE_CACHE` to select a different directory. Installation validates members and report provenance before making the cache visible to the app. A corrupt cache is rejected, not overwritten: point to a new cache directory and use the verified ZIP again. Without an explicit ZIP, an existing owner database or explicit database/report path keeps its existing behaviour. A fresh checkout with neither uses the pinned public release, with no credentials or archive rebuild. Cached bundles may be reacquired after a hosting restart or filesystem reset.

## Reproduce the release inputs

1. In an isolated export of the [manifest](../releases/development-v1.json)'s `source_revision`, put only the seven exact audited ZIPs in `data/raw/development/` (see [archive hashes](DATA_PROFILE.md)). Do not copy a database or report into this build. From that export root, run `python -B -m src.ingest_development` and `python -B -m src.backtest --output`. **Do not run the mapping loader**. The backtest opens the database read-only and uses public seed v1 in temporary SQLite tables.
2. From the E016 source root, use the packager with the resulting build and a retained copy of the approved E011 summary (used solely for equality comparison). The packager adds the `release_attribution` table to a temporary database copy, reruns the frozen backtest against it, and checks every summary row. It leaves the original build untouched.

   ```text
   python -B -m src.package_release --build <isolated-export> --reference <approved-e011-summary.json> --source-revision 336d13800e653a0b269a2484af767a6d248a5c79 --output-dir data/reports/e016-attributed-package
   ```

   Check the generated verification message and manifest. SQLite bytes can differ across independently rebuilt environments; the release ships one verified byte snapshot with its matching report. Do not automatically replace the published artifact or its checksums with those from a later rebuild. If revised upstream archives no longer match, use the authorised audited copies or stop.

## Local release verification — 26 December 2026

- A new SQLite database was built from the seven archives at the pinned hashes, without copying the owner's database. An independent GPT-6.2 Astra audit identified that the standalone notice did not place the ODC-BY 1.0 URI inside the SQLite file as required by [§4.2](https://opendatacommons.org/licenses/by/1-0/). The corrected database contains exactly the five base tables and one release-only attribution table (no stored style mapping); the standalone notice remains included.
- Publish only the **corrected** ZIP listed above. The original ZIP is superseded. The manifest records the corrected SQLite and report checksums, the unchanged notice checksum, the public seed v1 checksum and the source revision used for the analytics. This data-build revision is distinct from the application release commit and should not be changed to match it.
- The installer accepted the real local ZIP from an isolated source snapshot containing no development data, archive files, private research or generated report. A second invocation reused the verified cache without rewriting the database; an explicit missing or corrupt ZIP was rejected. Tests also cover modified cached files, unexpected ZIP paths and stale report provenance.
- Windows Python 3.14.11 / Streamlit 1.58.0: `python -m pip check` found no broken requirements; `python -B -m pytest -q -p no:cacheprovider tests` returned **92 passed in 7.64s** in the isolated snapshot. Local browser smoke checks confirmed the matchup, backtest and HTML attachment. The fingerprint regression confirmed CRLF and LF source checkouts produce the same identity. The pinned remote fetch was tested with a simulated response; the actual public asset, native Linux runtime and signed-out hosted app remain unverified until publication.
- **Attribution correction verification:** reinstalled the corrected ZIP into an empty cache and verified cache reuse. SQLite integrity returned `ok` and foreign-key checks found no violations. The five base tables matched the isolated build row for row; all seven archive checksums and 459 stored match hashes matched the audited JSON, and all 95 E011 summary rows agreed exactly. The unchanged public-seed and analytical method fingerprints were verified. On Windows, the full suite returned **93 passed in 9.17s** and `pip check` found no broken requirements.

## Public release verification and Cloud follow-up

Merged-main preflight at `f2f8dc0`: the unchanged corrected ZIP installed into a fresh local cache, its report provenance matched, and all 95 summary rows matched the retained E011 report. Streamlit AppTest confirmed the published-candidate Gaikwad–Bumrah counts and backtest display. The full suite returned **96 passed in 9.56 seconds**; `pip check` found no broken requirements. This does not verify the public download, clean clone or signed-out hosted app.

1. **Published release:** The owner verified the public ZIP checksum and a fresh GitHub clone of [v1.0.0](https://github.com/doozietam/matchup-room/releases/tag/v1.0.0) at commit `f1fd509a31642d6b73891c16880462779c7af348`. Automatic bundle retrieval and local functional smoke tests passed, with **96 tests passed in 10.62 seconds** and no broken requirements. Do not move the tag or replace its published asset.
2. **Clean-clone gate and fallback:** in a new directory, clone `v1.0.0` from GitHub. Use a fresh venv and a fresh cache path. Ensure no private research, source archives, databases or reports are present. Run the README dependency and test checks. Start without `MATCHUP_ROOM_BUNDLE` or local DB overrides to exercise the actual public URL. Verify the known results below; stop and restart using the same cache. Separately run the downloaded ZIP instructions above with a second fresh cache to verify the runnable fallback. Record OS, Python version, tag/commit, checksum and observed results. Verify on Linux as well as Windows before claiming both platforms are tested.
3. **Cloud gate (after approval):** Keep the existing [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) deployment on `doozietam/matchup-room`, branch `main`, entry point `app/workspace.py`, Python **3.14**. Once the E019 correction is approved and pushed to `main`, allow the host to pick up the revision or reboot it if necessary. No secrets or bundle overrides are required. Verify the checks below in a signed-out browser and record the public URL and revision. If Cloud remains unreliable, use the verified runnable release without dropping any checksum or provenance checks.

### Acceptance checks

- Match Setup offers the historic shortlist and shows cutoff **2024-05-26**.
- In Batter Analysis select MS Dhoni; with 2018–2024 selected, **Middle / Pace** shows shrunk gap **−32.69**.
- With Chennai Super Kings batting and Mumbai Indians bowling, check **RD Gaikwad vs JJ Bumrah** in Head-to-Head: **6 off 5**, **4 off 4**, and **19 off 8** in Powerplay, Middle and Death. Pin one phase on screen; the HTML download must still omit the direct-pair row.
- Backtest Results shows **65.89%** High+Medium, **63.27%** High, **67.50%** Medium.
- Match Plan serves an HTML attachment that opens offline and contains the selected batter and data attribution. Confirm a second launch reuses the verified cache without re-downloading or rebuilding.

### E019 startup correction

The host reported `ModuleNotFoundError: No module named 'app'` before the app opened the bundle. A module launch from the repository root usually exposes that directory to Python; a file-based runner can expose only the entrypoint directory. The entrypoint now derives the repository root from its own location before importing project modules. The published tag, asset and manifest are unchanged.

An isolated local launch with the pinned bundle reached Match Setup, Head-to-Head and Backtest Results. The ASGI response-order error also appeared locally in the framework's file-response stack, but the checked page, health, JavaScript and CSS requests returned HTTP 200 and the inspected views worked. The host-specific effect remains unverified; no dependency changes were made.
