# matchup-room
An evidence-driven IPL opposition analysis tool that evaluates batter vs bowling-type matchups, assigns trust ratings, and tests whether historical insights persist in later seasons. Being developed for the GeeksforGeeks × OpenAI Build with Codex challenge.

## Build the public development database

From the repository root, use Python 3.11 or newer:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -B -m src.ingest_development
.\.venv\Scripts\python.exe -B -m src.map_bowling_styles --mapping data/seeds/bowling_styles.v1.json
```

On macOS or Linux, use `python3` to create the environment and `.venv/bin/python` for the two build commands. The build uses the standard library. Ingestion downloads only the 2018–2024 Cricsheet year archives when missing. The mapping step is offline and does not require private audit files.

See [public seed coverage and attribution](docs/BOWLING_STYLE_MAPPING.md) for the expected counts, checksum, and handling of Unknown. The [data profile](docs/DATA_PROFILE.md) lists the archive URLs and audited checksums. New upstream archive revisions may change coverage or the player roster; the counts in the docs refer to the audited inputs.
