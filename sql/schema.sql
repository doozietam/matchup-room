CREATE TABLE IF NOT EXISTS matches (
    match_id TEXT PRIMARY KEY NOT NULL,
    season TEXT NOT NULL,
    match_date TEXT NOT NULL,
    team_one TEXT NOT NULL,
    team_two TEXT NOT NULL,
    scheduled_overs INTEGER NOT NULL CHECK (scheduled_overs > 0),
    outcome_json TEXT NOT NULL,
    source_sha256 TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS players (
    player_id TEXT PRIMARY KEY NOT NULL,
    display_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS innings (
    match_id TEXT NOT NULL REFERENCES matches (match_id),
    innings_number INTEGER NOT NULL CHECK (innings_number > 0),
    batting_team TEXT NOT NULL,
    super_over INTEGER NOT NULL CHECK (super_over IN (0, 1)),
    target_json TEXT,
    penalty_runs_json TEXT NOT NULL,
    PRIMARY KEY (match_id, innings_number)
);

CREATE TABLE IF NOT EXISTS deliveries (
    delivery_id TEXT PRIMARY KEY NOT NULL,
    match_id TEXT NOT NULL,
    innings_number INTEGER NOT NULL,
    over_number INTEGER NOT NULL CHECK (over_number >= 0),
    delivery_position INTEGER NOT NULL CHECK (delivery_position > 0),
    actual_delivery TEXT NOT NULL,
    batter_id TEXT NOT NULL REFERENCES players (player_id),
    bowler_id TEXT NOT NULL REFERENCES players (player_id),
    non_striker_id TEXT NOT NULL REFERENCES players (player_id),
    batter_runs INTEGER NOT NULL CHECK (batter_runs >= 0),
    extras_runs INTEGER NOT NULL CHECK (extras_runs >= 0),
    total_runs INTEGER NOT NULL CHECK (total_runs = batter_runs + extras_runs),
    extras_json TEXT NOT NULL,
    non_boundary INTEGER NOT NULL CHECK (non_boundary IN (0, 1)),
    UNIQUE (match_id, innings_number, over_number, delivery_position),
    FOREIGN KEY (match_id, innings_number) REFERENCES innings (match_id, innings_number)
);

CREATE TABLE IF NOT EXISTS wickets (
    delivery_id TEXT NOT NULL REFERENCES deliveries (delivery_id),
    wicket_position INTEGER NOT NULL CHECK (wicket_position > 0),
    player_out_id TEXT NOT NULL REFERENCES players (player_id),
    kind TEXT NOT NULL,
    PRIMARY KEY (delivery_id, wicket_position)
);
