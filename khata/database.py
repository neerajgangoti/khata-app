"""SQLite access. `transaction()` saves everything, or nothing if an error occurs."""
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    is_demo       INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS expenses (
    id       INTEGER PRIMARY KEY,
    user_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    spent_on TEXT NOT NULL,
    item     TEXT NOT NULL,
    category TEXT NOT NULL,
    paise    INTEGER NOT NULL CHECK (paise > 0),
    deleted  INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS expenses_by_day ON expenses (user_id, spent_on);
CREATE TABLE IF NOT EXISTS budgets (
    user_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category TEXT NOT NULL,
    paise    INTEGER NOT NULL CHECK (paise > 0),
    PRIMARY KEY (user_id, category)
);
"""


class Database:
    def __init__(self, path: Path | str):
        self.path = str(path)

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    def create_tables(self) -> None:
        with self.transaction() as conn:
            conn.executescript(SCHEMA)
