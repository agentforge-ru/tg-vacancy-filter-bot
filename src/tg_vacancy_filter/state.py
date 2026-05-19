"""Persistent state: track which vacancies have been seen."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS seen_vacancies (
    url TEXT PRIMARY KEY,
    seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    forwarded INTEGER DEFAULT 0,
    score INTEGER,
    reason TEXT
);

CREATE INDEX IF NOT EXISTS idx_seen_at ON seen_vacancies(seen_at);
"""


@contextmanager
def get_db(path: str):
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    try:
        yield conn
    finally:
        conn.commit()
        conn.close()


def is_seen(db_path: str, url: str) -> bool:
    with get_db(db_path) as conn:
        cur = conn.execute("SELECT 1 FROM seen_vacancies WHERE url = ?", (url,))
        return cur.fetchone() is not None


def mark_seen(db_path: str, url: str, *, forwarded: bool, score: int | None, reason: str | None) -> None:
    with get_db(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO seen_vacancies (url, forwarded, score, reason) VALUES (?, ?, ?, ?)",
            (url, 1 if forwarded else 0, score, reason),
        )
