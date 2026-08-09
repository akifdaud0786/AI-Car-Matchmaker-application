"""SQLite persistence for the mock marketplace and session state."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Iterable

from app.models.schemas import Car, SessionState

SCHEMA = """
CREATE TABLE IF NOT EXISTS cars (
    id TEXT PRIMARY KEY,
    data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    data TEXT NOT NULL
);
"""


def get_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.executescript(SCHEMA)
    return conn


def seed_cars_if_empty(conn: sqlite3.Connection, seed_json_path: Path) -> int:
    cur = conn.execute("SELECT COUNT(*) FROM cars")
    count = cur.fetchone()[0]
    if count > 0:
        return count
    cars = json.loads(seed_json_path.read_text())
    conn.executemany(
        "INSERT OR REPLACE INTO cars (id, data) VALUES (?, ?)",
        [(c["id"], json.dumps(c)) for c in cars],
    )
    conn.commit()
    return len(cars)


def all_cars(conn: sqlite3.Connection) -> list[Car]:
    rows = conn.execute("SELECT data FROM cars").fetchall()
    return [Car(**json.loads(r[0])) for r in rows]


def get_car_by_id(conn: sqlite3.Connection, car_id: str) -> Car | None:
    row = conn.execute("SELECT data FROM cars WHERE id = ?", (car_id,)).fetchone()
    return Car(**json.loads(row[0])) if row else None


def save_session(conn: sqlite3.Connection, state: SessionState) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO sessions (session_id, data) VALUES (?, ?)",
        (state.session_id, state.model_dump_json()),
    )
    conn.commit()


def load_session(conn: sqlite3.Connection, session_id: str) -> SessionState | None:
    row = conn.execute(
        "SELECT data FROM sessions WHERE session_id = ?", (session_id,)
    ).fetchone()
    return SessionState.model_validate_json(row[0]) if row else None
