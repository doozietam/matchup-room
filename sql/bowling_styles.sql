CREATE TABLE IF NOT EXISTS bowling_styles_retrospective (
    player_id TEXT PRIMARY KEY NOT NULL REFERENCES players(player_id),
    style TEXT NOT NULL CHECK (style IN ('pace', 'spin', 'unknown')),
    arm TEXT CHECK (arm IN ('left', 'right')),
    subtype TEXT,
    source_date TEXT,
    source_url TEXT,
    note TEXT,
    CHECK ((style = 'unknown' AND arm IS NULL AND subtype IS NULL AND note IS NOT NULL)
        OR (style <> 'unknown' AND source_date IS NOT NULL AND source_url IS NOT NULL))
);

CREATE TABLE IF NOT EXISTS bowling_styles_preseason (
    player_id TEXT NOT NULL REFERENCES players(player_id),
    season INTEGER NOT NULL CHECK (season BETWEEN 2018 AND 2024),
    cutoff_date TEXT NOT NULL,
    style TEXT NOT NULL CHECK (style IN ('pace', 'spin', 'unknown')),
    arm TEXT CHECK (arm IN ('left', 'right')),
    subtype TEXT,
    source_date TEXT CHECK (source_date < cutoff_date),
    source_url TEXT,
    note TEXT,
    PRIMARY KEY (player_id, season),
    CHECK ((style = 'unknown' AND arm IS NULL AND subtype IS NULL AND note IS NOT NULL)
        OR (style <> 'unknown' AND source_date IS NOT NULL AND source_url IS NOT NULL))
);

