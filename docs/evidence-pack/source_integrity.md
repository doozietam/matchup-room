# Source inventory and integrity report

## Audit method and source boundary

Audited on 30–31 December 2026. SHA-256 and byte size were recorded for every file in the supplied external `Evidence Pack` folder. The raw files were read-only; only redacted derivatives are intended for this repository. Source aliases in [`source_inventory.csv`](./source_inventory.csv) replace session IDs and local paths. Hashes allow the owner to match a derivative claim to the original without publishing raw identifiers.

The source inventory includes the request export, session streams, four supplied E001/E005 screenshots, existing generated metadata JSON, helper scripts and a VS Code log archive. The nested host log contents were not inspected because they may contain account/session identifiers or credentials; only archive member names were inspected. Three `.jsonl.zst` files decode to one metadata-only session record each, not conversational records. The Dec. 18 compressed session contains four turn contexts and token snapshots. No extraction files were written back to the source folder.

## Project repository artifacts

- Git source is available from the local repository at current HEAD `b54cf5e…`; the full SHA is in the index. Relevant production and test paths are listed in the master index and lifecycle report.
- The public release manifest is [`releases/development-v1.json`](../../releases/development-v1.json); `releases/NOTICE.txt` supplies attribution. The database and release ZIP are not tracked in the working tree (data is ignored); the release asset is documented as 3,811,191 bytes with SHA-256 `424f1af670c4f00e170e8222adffafbc46589525bed8534644e2feee783d5af8`.
- Local print-review HTML, PDF and PNG artifacts exist under [`data/reports/e020-print-review/`](../../data/reports/e020-print-review/), are Git-ignored, and were not regenerated for this audit. Byte-identical selected copies and their hashes are included under [`visual_artifacts/`](./visual_artifacts/) and in [`copied_artifacts_manifest.csv`](./copied_artifacts_manifest.csv). They are local evidence, not proof that E021 is on GitHub.
- The checked-in evidence log is [`docs/EVIDENCE_LOG.md`](../EVIDENCE_LOG.md), with entries E006–E021. E001/E005 screenshots were supplied separately and byte-identical selected copies are included under [`visual_artifacts/`](./visual_artifacts/); no other screenshot folders were present in the supplied evidence directory.

## Integrity and completeness observations

- 15 raw session files were present: 11 uncompressed `.jsonl` and 4 compressed `.jsonl.zst`; all file hashes are in the CSV. The uncompressed stream pass had no malformed JSONL lines. The current decoded turn-context inventory found 89 unique turn IDs and 31 repeated context records; no conflicting model/effort pair was observed for a repeated turn.
- Chat export SHA-256: `4996205c4be7b9530c601a5fca0364078c4cf2e4732437f111d4b63b00da2958`; 79 request records, 79 distinct prompt texts, timestamps spanning Dec. 15–30 IST, and no reasoning-effort field.
- Several existing derived inventories are not complete for all supplied sources. The 85-turn model report omitted the Dec. 18 compressed four-turn file; the existing activity scripts have differing directory and duplicate-file filters. They were inspected, not rerun or overwritten.
- No separate checked-in E001–E005 or E022–E026 evidence documents were found; the E-log itself spans E006–E021. This is a completeness finding for the inspected repository, not an assertion about external records.
- Original full session data, Copilot export, local host logs, private research workbook/mapping and local database remain outside this derivative pack. Do not publish them. Redacted prompt/final-response tables still require owner review before external submission because text redaction cannot guarantee that every contextual personal detail has been removed.

