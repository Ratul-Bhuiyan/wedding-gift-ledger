"""SQLite connection + schema. SHARED FILE: schema changes need a team PR."""
import sqlite3
from contextlib import contextmanager

from app.shared import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS households (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    display_name TEXT NOT NULL,
    relation     TEXT,
    is_family    INTEGER NOT NULL DEFAULT 0,
    created_at   TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS members (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    household_id INTEGER NOT NULL REFERENCES households(id) ON DELETE CASCADE,
    name         TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    raw_text   TEXT NOT NULL,
    image_path TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- amount is NULL when unknown. NULL is not zero: never show it as 0.
CREATE TABLE IF NOT EXISTS gifts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    household_id INTEGER REFERENCES households(id),
    note_id      INTEGER REFERENCES notes(id),
    giver_hint   TEXT,
    type         TEXT NOT NULL DEFAULT 'unknown',   -- object | clothing | cash | unknown
    description  TEXT,
    amount       INTEGER,
    wedding_name TEXT,
    wedding_date TEXT,
    status       TEXT NOT NULL DEFAULT 'needs_info', -- complete | needs_info
    missing      TEXT,                               -- 'giver', 'contents' or 'giver,contents'
    created_at   TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS thanks (
    household_id INTEGER PRIMARY KEY REFERENCES households(id) ON DELETE CASCADE,
    status       TEXT NOT NULL DEFAULT 'not_thanked', -- not_thanked | drafted | sent
    language     TEXT NOT NULL DEFAULT 'en',          -- en | bn
    draft_text   TEXT,
    stale        INTEGER NOT NULL DEFAULT 0,          -- 1 = gift info changed after drafting
    updated_at   TEXT
);
"""


def get_conn() -> sqlite3.Connection:
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def connect():
    conn = get_conn()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)
