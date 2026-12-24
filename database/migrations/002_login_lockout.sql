PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS login_lockouts (
    username        TEXT    PRIMARY KEY CHECK (length(trim(username)) > 0),
    failed_attempts INTEGER NOT NULL DEFAULT 0 CHECK (failed_attempts >= 0),
    locked_until    TEXT    NULL,
    updated_at      TEXT    NOT NULL
);
