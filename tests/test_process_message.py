import sqlite3
from datetime import datetime

import pytest

from listener.utils import tools


@pytest.fixture
def conn():
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE messages (id TEXT PRIMARY KEY, user TEXT, timestamp TEXT, "
        "beer_count INTEGER, synced INTEGER DEFAULT 0)"
    )
    yield conn
    conn.close()


@pytest.fixture
def fake_messages(monkeypatch):
    """Messages are plain dicts; patch the DOM readers to read from them."""
    monkeypatch.setattr(tools, "is_rendered", lambda msg: True)
    monkeypatch.setattr(
        tools, "extract_user_timestamp", lambda msg: (msg["time"], msg["user"], None)
    )
    monkeypatch.setattr(tools, "get_beer_count", lambda msg: msg.get("beers"))
    monkeypatch.setattr(tools, "has_image_thumb", lambda msg: msg.get("thumb", False))
    monkeypatch.setattr(tools, "extract_message_datetime", lambda msg: msg.get("wa_date"))


def scan(conn, messages, start):
    """Feed messages newest to oldest, as the initial scan does."""
    state = (start.hour, start.minute, start.date())
    for i, msg in enumerate(messages):
        state = tools.process_message(msg, f"m{i}", set(), *state, conn)
    return dict(conn.execute("SELECT id, timestamp FROM messages").fetchall())


def test_catch_up_scan_dates_old_messages_from_whatsapp_labels(conn, fake_messages):
    # Nov 10, 2026 at 13:00 the scan reaches back into August: the Nov 9/10 bug
    saved = scan(
        conn,
        [
            {"user": "a", "time": "9:07 PM", "beers": 1, "wa_date": datetime(2026, 8, 22, 21, 7)},
            {"user": "b", "time": "8:15 PM", "beers": 1},  # uncaptioned photo, no label
            {"user": "c", "time": "11:40 PM"},  # chat message, not a beer
            {"user": "c", "time": "1:10 AM", "wa_date": datetime(2026, 8, 21, 1, 10)},
            {"user": "d", "time": "11:50 PM", "beers": 2},  # the night before the label
        ],
        datetime(2026, 11, 10, 13, 0),
    )
    assert saved == {
        "m0": "2026-08-22T21:07:00Z",
        "m1": "2026-08-22T20:15:00Z",
        "m4": "2026-08-20T23:50:00Z",
    }


def test_without_labels_falls_back_to_rollover(conn, fake_messages):
    saved = scan(
        conn,
        [
            {"user": "a", "time": "1:00 AM", "beers": 1},
            {"user": "b", "time": "11:30 PM", "beers": 1},
        ],
        datetime(2026, 11, 6, 2, 0),
    )
    assert saved == {"m0": "2026-11-06T01:00:00Z", "m1": "2026-11-05T23:30:00Z"}


def test_photo_still_loading_is_retried_next_pass(conn, fake_messages):
    seen = set()
    state = (19, 0, datetime(2026, 12, 17).date())
    loading = {"user": "a", "time": "6:29 PM", "thumb": True}
    tools.process_message(loading, "m0", seen, *state, conn)
    assert "m0" not in seen

    loaded = {**loading, "beers": 3}
    tools.process_message(loaded, "m0", seen, *state, conn)
    assert "m0" in seen
    assert conn.execute("SELECT beer_count FROM messages").fetchall() == [(3,)]
