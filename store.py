"""Shared storage layer: SQLite read/write plus watermark tracking.

ALL three pipelines (batch, micro-batch, streaming) write through here, and
the dashboard reads through here. This is the "store" box from the diagram --
the shared backbone every pipeline reuses. Pure standard library, so this file
needs no extra installs.

Run it directly to create the database and insert one seed row:

    python store.py
"""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

import config


def _now():
    """Current UTC time as an ISO string."""
    return datetime.now(timezone.utc).isoformat()


def get_connection():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row  # lets us read rows like dicts: row["price"]
    return conn


@contextmanager
def _db():
    """Open a connection, commit on success, always close. Use with `with`."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    """Create tables if they don't exist. Safe to call on every run."""
    with _db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS observations (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                source      TEXT NOT NULL,   -- which pipeline wrote it
                symbol      TEXT NOT NULL,
                ts          TEXT NOT NULL,   -- when the observation happened
                price       REAL NOT NULL,
                ingested_at TEXT NOT NULL    -- when our pipeline stored it
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS watermarks (
                pipeline TEXT PRIMARY KEY,    -- e.g. 'micro_batch'
                last_ts  TEXT NOT NULL        -- last observation timestamp seen
            )
            """
        )


def insert_observations(rows):
    """Append a list of observation dicts.

    Each row needs: source, symbol, ts, price.
    `ingested_at` is stamped automatically. Returns rows written.
    """
    now = _now()
    payload = [
        (r["source"], r["symbol"], r["ts"], float(r["price"]), now)
        for r in rows
    ]
    with _db() as conn:
        conn.executemany(
            "INSERT INTO observations (source, symbol, ts, price, ingested_at) "
            "VALUES (?, ?, ?, ?, ?)",
            payload,
        )
    return len(payload)


def read_observations(limit=500, symbol=None):
    """Return recent observations as a list of dicts, newest first."""
    query = "SELECT * FROM observations"
    params = []
    if symbol:
        query += " WHERE symbol = ?"
        params.append(symbol)
    query += " ORDER BY ts DESC LIMIT ?"
    params.append(limit)
    with _db() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]


def count_observations():
    with _db() as conn:
        return conn.execute(
            "SELECT COUNT(*) AS n FROM observations"
        ).fetchone()["n"]


def delete_by_source(source):
    """Remove all rows a given pipeline previously wrote.

    Lets the batch pipeline do a clean 'full refresh' -- wipe its old output,
    then reload -- so re-running it doesn't pile up duplicate rows.
    Returns the number of rows deleted.
    """
    with _db() as conn:
        cur = conn.execute(
            "DELETE FROM observations WHERE source = ?", (source,)
        )
        return cur.rowcount


# --- Watermark helpers (used by the micro-batch pipeline in Phase 2) -------
# A watermark is just a bookmark: the timestamp of the last row we processed,
# so next time we only grab what's new and never double-count.

def get_watermark(pipeline):
    """Return the last timestamp this pipeline processed, or None."""
    with _db() as conn:
        row = conn.execute(
            "SELECT last_ts FROM watermarks WHERE pipeline = ?", (pipeline,)
        ).fetchone()
    return row["last_ts"] if row else None


def set_watermark(pipeline, last_ts):
    """Record the last timestamp this pipeline processed (insert or update)."""
    with _db() as conn:
        conn.execute(
            "INSERT INTO watermarks (pipeline, last_ts) VALUES (?, ?) "
            "ON CONFLICT(pipeline) DO UPDATE SET last_ts = excluded.last_ts",
            (pipeline, last_ts),
        )


def _seed():
    """Insert one row so the dashboard has something to show on first launch."""
    init_db()
    if count_observations() == 0:
        insert_observations([
            {
                "source": "seed",
                "symbol": config.SYMBOL,
                "ts": _now(),
                "price": 65000.0,
            }
        ])
        print("Seeded 1 row.")
    else:
        print(f"Database already has {count_observations()} rows; not seeding.")


if __name__ == "__main__":
    _seed()
    print(f"Database ready at: {config.DB_PATH}")
    print(f"Total rows: {count_observations()}")