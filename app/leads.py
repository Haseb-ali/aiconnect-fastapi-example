"""Validates demo requests and stores them in SQLite."""

import os
import re
import secrets
import sqlite3
from contextlib import closing
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

MAX_DAYS_AHEAD = 60
EMAIL = re.compile(r"[^@\s]+@[^@\s.]+(\.[^@\s.]+)+")

SCHEMA = """CREATE TABLE IF NOT EXISTS leads (
  reference TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT NOT NULL,
  company TEXT NOT NULL,
  day TEXT NOT NULL,
  time TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE (email, day, time)
)"""


class LeadError(ValueError):
    """A request the visitor can correct. The model reads the message."""


def db_path() -> Path:
    return Path(os.environ.get("LEADS_DB", "data/leads.db"))


def today() -> date:
    return datetime.now(UTC).date()


def _clean(label: str, value: str) -> str:
    value = " ".join(value.split())
    if not value:
        raise LeadError(f"{label} is empty. Ask the visitor for it.")
    return value


def _check_day(day: str) -> str:
    try:
        parsed = date.fromisoformat(day)
    except ValueError:
        raise LeadError("day must be a real date written YYYY-MM-DD.") from None
    first, last = today() + timedelta(days=1), today() + timedelta(days=MAX_DAYS_AHEAD)
    if not first <= parsed <= last:
        raise LeadError(f"day must be from {first} to {last}.")
    if parsed.weekday() >= 5:
        raise LeadError("Demo calls run Monday to Friday. Offer a weekday.")
    return parsed.isoformat()


def save_lead(name: str, email: str, company: str, day: str, time: str) -> dict:
    name, company = _clean("name", name), _clean("company", company)
    email = email.strip().lower()
    if not EMAIL.fullmatch(email):
        raise LeadError("email is not a valid address. Ask the visitor to check it.")
    day = _check_day(day)

    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(SCHEMA)
        # A repeated call for the same email and slot gives back the first reference.
        db.execute(
            "INSERT INTO leads VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT (email, day, time) DO NOTHING",
            (
                f"DEMO-{secrets.token_hex(3).upper()}",
                name,
                email,
                company,
                day,
                time,
                datetime.now(UTC).isoformat(timespec="seconds"),
            ),
        )
        (reference,) = db.execute(
            "SELECT reference FROM leads WHERE email = ? AND day = ? AND time = ?", (email, day, time)
        ).fetchone()
    return {"reference": reference, "day": day, "time": f"{time} UTC", "status": "requested"}
