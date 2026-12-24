PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS ai_suggestions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id    INTEGER NULL REFERENCES tickets(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    requested_by INTEGER NOT NULL REFERENCES users(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    capability   TEXT    NOT NULL CHECK (capability IN ('classification', 'priority', 'summary', 'reply_draft')),
    model_name   TEXT    NOT NULL CHECK (length(trim(model_name)) > 0),
    status       TEXT    NOT NULL CHECK (status IN ('generated', 'accepted', 'rejected', 'unavailable', 'validation_failed')),
    created_at   TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_ai_suggestions_ticket_created
    ON ai_suggestions (ticket_id, created_at);
