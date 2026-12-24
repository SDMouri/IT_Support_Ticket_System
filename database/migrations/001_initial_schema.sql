PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE CHECK (length(trim(username)) > 0),
    role          TEXT    NOT NULL CHECK (role IN ('Employee', 'IT Support Agent', 'Admin')),
    password_hash TEXT    NOT NULL CHECK (length(password_hash) > 0),
    password_salt TEXT    NOT NULL CHECK (length(password_salt) > 0),
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at    TEXT    NOT NULL,
    updated_at    TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS categories (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT    NOT NULL UNIQUE CHECK (length(trim(name)) > 0),
    is_active  INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT    NOT NULL,
    updated_at TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS tickets (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_key      TEXT    NOT NULL UNIQUE CHECK (ticket_key LIKE 'TKT-%'),
    title           TEXT    NOT NULL CHECK (length(trim(title)) BETWEEN 5 AND 150),
    description     TEXT    NOT NULL CHECK (length(trim(description)) BETWEEN 10 AND 5000),
    category_id     INTEGER NOT NULL,
    priority        TEXT    NOT NULL DEFAULT 'Medium'
                            CHECK (priority IN ('Low', 'Medium', 'High', 'Critical')),
    status          TEXT    NOT NULL DEFAULT 'Open'
                            CHECK (status IN (
                                'Open',
                                'Assigned',
                                'In Progress',
                                'Pending',
                                'Resolved',
                                'Closed',
                                'Reopened'
                            )),
    created_by      INTEGER NOT NULL,
    assigned_to     INTEGER NULL,
    resolution_note TEXT    NULL,
    created_at      TEXT    NOT NULL,
    updated_at      TEXT    NOT NULL,
    resolved_at     TEXT    NULL,
    closed_at       TEXT    NULL,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    FOREIGN KEY (created_by)  REFERENCES users(id)      ON UPDATE RESTRICT ON DELETE RESTRICT,
    FOREIGN KEY (assigned_to) REFERENCES users(id)      ON UPDATE RESTRICT ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS comments (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id   INTEGER NOT NULL,
    author_id   INTEGER NOT NULL,
    body        TEXT    NOT NULL CHECK (length(trim(body)) BETWEEN 1 AND 3000),
    is_internal INTEGER NOT NULL DEFAULT 0 CHECK (is_internal IN (0, 1)),
    created_at  TEXT    NOT NULL,
    FOREIGN KEY (ticket_id) REFERENCES tickets(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    FOREIGN KEY (author_id) REFERENCES users(id)   ON UPDATE RESTRICT ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS ticket_history (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id  INTEGER NOT NULL,
    changed_by INTEGER NOT NULL,
    field_name TEXT    NOT NULL CHECK (length(trim(field_name)) > 0),
    old_value  TEXT    NULL,
    new_value  TEXT    NULL,
    changed_at TEXT    NOT NULL,
    FOREIGN KEY (ticket_id)  REFERENCES tickets(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    FOREIGN KEY (changed_by) REFERENCES users(id)   ON UPDATE RESTRICT ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_tickets_created_by
    ON tickets (created_by);

CREATE INDEX IF NOT EXISTS idx_tickets_assigned_to
    ON tickets (assigned_to);

CREATE INDEX IF NOT EXISTS idx_tickets_status_priority
    ON tickets (status, priority);

CREATE INDEX IF NOT EXISTS idx_tickets_category_id
    ON tickets (category_id);

CREATE INDEX IF NOT EXISTS idx_comments_ticket_internal
    ON comments (ticket_id, is_internal, created_at);

CREATE INDEX IF NOT EXISTS idx_history_ticket_changed_at
    ON ticket_history (ticket_id, changed_at);
