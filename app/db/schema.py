-- Sadhana AI — AlloyDB (PostgreSQL) Schema
-- Run once on first deploy via Cloud Shell or migration job

CREATE TABLE IF NOT EXISTS practices (
    id            SERIAL PRIMARY KEY,
    user_id       TEXT NOT NULL,
    date          DATE NOT NULL,
    type          TEXT CHECK (type IN ('asana', 'pranayama', 'nidra', 'meditation')),
    duration_mins INTEGER DEFAULT 30,
    energy_before INTEGER CHECK (energy_before BETWEEN 1 AND 5),
    energy_after  INTEGER CHECK (energy_after BETWEEN 1 AND 5),
    completed     BOOLEAN DEFAULT TRUE,
    created_at    TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (user_id, date)
);

CREATE TABLE IF NOT EXISTS streaks (
    user_id             TEXT PRIMARY KEY,
    current_streak      INTEGER DEFAULT 0,
    longest_streak      INTEGER DEFAULT 0,
    last_practice_date  DATE,
    total_sessions      INTEGER DEFAULT 0,
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS journal_entries (
    id         SERIAL PRIMARY KEY,
    user_id    TEXT NOT NULL,
    date       DATE NOT NULL,
    content    TEXT,
    mood_score INTEGER CHECK (mood_score BETWEEN 1 AND 5),
    mood_tag   TEXT CHECK (mood_tag IN ('resistant', 'open', 'tired', 'energised', 'neutral')),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (user_id, date)
);

CREATE INDEX IF NOT EXISTS idx_practices_user_date
    ON practices(user_id, date DESC);

CREATE INDEX IF NOT EXISTS idx_journal_user_date
    ON journal_entries(user_id, date DESC);

CREATE INDEX IF NOT EXISTS idx_practices_completed
    ON practices(user_id, completed, date DESC);