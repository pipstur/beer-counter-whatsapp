import sqlite3

from data.utils.db_utils import save_message


def test_duplicate_insert_does_not_hold_the_write_lock(tmp_path):
    db = tmp_path / "beer.db"
    listener = sqlite3.connect(db)
    listener.execute(
        "CREATE TABLE messages (id TEXT PRIMARY KEY, user TEXT, timestamp TEXT, "
        "beer_count INTEGER, synced INTEGER DEFAULT 0)"
    )
    save_message(listener, "m0", "a", "2026-12-24T18:00:00Z", 1)
    save_message(listener, "m0", "a", "2026-12-24T18:00:00Z", 1)

    pusher = sqlite3.connect(db, timeout=0.1)
    pusher.execute("UPDATE messages SET synced = 1")
    pusher.commit()
