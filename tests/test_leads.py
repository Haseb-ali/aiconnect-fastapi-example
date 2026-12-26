import sqlite3
from datetime import timedelta

import pytest

from app.leads import today


def next_weekday(weekday: int) -> str:
    start = today() + timedelta(days=1)
    return (start + timedelta(days=(weekday - start.weekday()) % 7)).isoformat()


def lead(**changes):
    values = {"name": "Ada Lovelace", "email": "ada@example.com", "company": "Engines", "time": "10:00"}
    return values | {"day": next_weekday(4)} | changes


def test_saves_a_lead(tool, leads_db):
    result = tool("request_demo", **lead())
    reference = result["structuredContent"]["reference"]
    with sqlite3.connect(leads_db) as db:
        rows = db.execute("SELECT reference, name, email FROM leads").fetchall()
    assert rows == [(reference, "Ada Lovelace", "ada@example.com")]


def test_a_repeated_call_keeps_one_lead(tool):
    first, second = tool("request_demo", **lead()), tool("request_demo", **lead(email="ADA@example.com"))
    assert first["structuredContent"]["reference"] == second["structuredContent"]["reference"]


@pytest.mark.parametrize(
    "changes",
    [
        {"name": "  "},
        {"company": ""},
        {"email": "not-an-email"},
        {"email": "a@b"},
        {"day": "Friday"},
        {"day": "2020-01-03"},
        {"day": (today() + timedelta(days=90)).isoformat()},
        {"day": next_weekday(5)},
        {"time": "03:00"},
    ],
)
def test_refuses_bad_values_and_saves_nothing(tool, leads_db, changes):
    assert tool("request_demo", **lead(**changes))["isError"]
    assert not leads_db.exists()
