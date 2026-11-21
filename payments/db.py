from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, time, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

BUSINESS = {
    "name": "Mama Zawadi General Store",
    "owner": "Zawadi Achieng",
    "type": "Retail",
}

UPCOMING_STATUSES = (
    "awaiting_confirmation",
    "awaiting_recipient",
    "pending",
    "scheduled",
)
HISTORY_STATUSES = ("completed", "cancelled")


def database_path() -> str:
    configured = os.getenv("DATABASE_PATH", "").strip()
    if configured:
        return configured
    return str(BASE_DIR / "data" / "voicedesk.db")


def _stamp(day: date) -> str:
    return datetime.combine(day, time(12, 0)).isoformat(timespec="seconds")


def _seed(conn: sqlite3.Connection) -> None:
    count = conn.execute("SELECT COUNT(*) AS n FROM aliases").fetchone()["n"]
    if count:
        return
    now = datetime.now().isoformat(timespec="seconds")
    aliases = [
        ("wanjiru", "Wanjiru Kamau", "0712000111", "mpesa"),
        ("wanjiru supplies", "Wanjiru Supplies Ltd", "0799000222", "till"),
        ("dairy", "Kisumu Dairy Co-op", "0722001100", "mpesa"),
        ("unga", "Unga Wholesalers", "0733111222", "bank"),
        ("otieno", "Otieno Hardware", "0744555666", "mpesa"),
        ("achieng", "Achieng Mwangi", "0700112233", "mpesa"),
    ]
    conn.executemany(
        "INSERT INTO aliases (alias, display_name, phone, channel, created_at) VALUES (?,?,?,?,?)",
        [(alias, name, phone, channel, now) for alias, name, phone, channel in aliases],
    )
    alias_ids = {
        row["alias"]: row["id"]
        for row in conn.execute("SELECT id, alias FROM aliases")
    }
    today = date.today()
    completed = [
        (0, "in", 42000, "Otieno Hardware", "M-Pesa", "otieno"),
        (0, "in", 29500, "Achieng Mwangi", "Cash", "achieng"),
        (0, "out", 24800, "Unga Wholesalers", "Bank", "unga"),
        (1, "in", 64000, "Walk-in sales", "Cash", None),
        (1, "out", 18000, "Delivery rider", "M-Pesa", None),
        (2, "in", 58000, "Otieno Hardware", "M-Pesa", "otieno"),
        (2, "out", 22000, "Kisumu Dairy Co-op", "M-Pesa", "dairy"),
        (3, "in", 71000, "Walk-in sales", "Cash", None),
        (3, "out", 26000, "Unga Wholesalers", "Bank", "unga"),
        (6, "in", 88000, "Achieng Mwangi", "M-Pesa", "achieng"),
        (6, "out", 31000, "Shop rent", "Bank", None),
        (14, "in", 54000, "Walk-in sales", "Cash", None),
        (14, "out", 19000, "Delivery rider", "M-Pesa", None),
        (21, "in", 47000, "Otieno Hardware", "M-Pesa", "otieno"),
        (21, "out", 16000, "Kisumu Dairy Co-op", "M-Pesa", "dairy"),
    ]
    for days_ago, direction, amount, party, method, alias in completed:
        day = today - timedelta(days=days_ago)
        stamp = _stamp(day)
        cur = conn.execute(
            """
            INSERT INTO payments (
                direction, amount, currency, alias_id, party_name, phone, purpose, method,
                status, scheduled_for, source, transcript, created_at, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                direction,
                amount,
                "KES",
                alias_ids.get(alias) if alias else None,
                party,
                None,
                "Recorded sale" if direction == "in" else "Recorded expense",
                method,
                "completed",
                day.isoformat(),
                "seed",
                None,
                stamp,
                stamp,
            ),
        )
        conn.execute(
            """
            INSERT INTO ledger (
                direction, amount, party_name, method, occurred_on, payment_id, source, note, created_at
            ) VALUES (?,?,?,?,?,?,?,?,?)
            """,
            (
                direction,
                amount,
                party,
                method,
                day.isoformat(),
                cur.lastrowid,
                "seed",
                None,
                stamp,
            ),
        )
    upcoming = [
        ("out", 16800, "dairy", "Kisumu Dairy Co-op", "milk delivery", "pending", today),
        ("out", 38000, "unga", "Unga Wholesalers", "flour restock", "scheduled", today + timedelta(days=1)),
    ]
    for direction, amount, alias, party, purpose, status, day in upcoming:
        conn.execute(
            """
            INSERT INTO payments (
                direction, amount, currency, alias_id, party_name, phone, purpose, method,
                status, scheduled_for, source, transcript, created_at, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                direction,
                amount,
                "KES",
                alias_ids[alias],
                party,
                None,
                purpose,
                "mpesa",
                status,
                day.isoformat(),
                "seed",
                None,
                now,
                now,
            ),
        )


def _ensure(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS aliases (
            id INTEGER PRIMARY KEY,
            alias TEXT NOT NULL COLLATE NOCASE UNIQUE,
            display_name TEXT NOT NULL,
            phone TEXT,
            channel TEXT NOT NULL DEFAULT 'mpesa',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY,
            direction TEXT NOT NULL,
            amount INTEGER NOT NULL,
            currency TEXT NOT NULL DEFAULT 'KES',
            alias_id INTEGER REFERENCES aliases(id) ON DELETE SET NULL,
            party_name TEXT NOT NULL,
            phone TEXT,
            purpose TEXT,
            method TEXT,
            status TEXT NOT NULL,
            scheduled_for TEXT,
            source TEXT,
            transcript TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS claims (
            id INTEGER PRIMARY KEY,
            kind TEXT NOT NULL,
            status TEXT NOT NULL,
            question TEXT NOT NULL,
            payment_id INTEGER REFERENCES payments(id) ON DELETE CASCADE,
            options_json TEXT,
            draft_json TEXT,
            resolution_json TEXT,
            created_at TEXT NOT NULL,
            resolved_at TEXT
        );
        CREATE TABLE IF NOT EXISTS ledger (
            id INTEGER PRIMARY KEY,
            direction TEXT NOT NULL,
            amount INTEGER NOT NULL,
            party_name TEXT NOT NULL,
            method TEXT,
            occurred_on TEXT NOT NULL,
            payment_id INTEGER,
            source TEXT,
            note TEXT,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_payments_status ON payments(status);
        CREATE INDEX IF NOT EXISTS idx_claims_status ON claims(status);
        CREATE INDEX IF NOT EXISTS idx_ledger_day ON ledger(occurred_on);
        """
    )
    _seed(conn)


@contextmanager
def connection():
    path = database_path()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        _ensure(conn)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
