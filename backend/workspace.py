import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DATABASE = Path(os.environ.get("CHEMLAB_DB_PATH") or Path.home().joinpath(".chemlab-cloud", "workspace.sqlite3")).expanduser()
ACTIVITY_SCHEMA = """
    CREATE TABLE IF NOT EXISTS activity (
        owner TEXT NOT NULL DEFAULT '',
        kind TEXT NOT NULL,
        key TEXT NOT NULL,
        title TEXT NOT NULL,
        detail TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        PRIMARY KEY (owner, kind, key)
    )
"""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


@contextmanager
def connection():
    database = sqlite3.connect(DATABASE, timeout=8)
    database.row_factory = sqlite3.Row
    try:
        with database:
            yield database
    finally:
        database.close()


def initialize():
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    with connection() as database:
        database.execute("PRAGMA journal_mode = WAL")
        database.execute("BEGIN IMMEDIATE")
        database.execute("""
            CREATE TABLE IF NOT EXISTS entries (
                id TEXT PRIMARY KEY,
                owner TEXT NOT NULL DEFAULT '',
                kind TEXT NOT NULL CHECK(kind IN ('molecule', 'experiment', 'note')),
                title TEXT NOT NULL,
                notes TEXT NOT NULL,
                snapshot TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        database.execute(ACTIVITY_SCHEMA)
        if "owner" not in {row["name"] for row in database.execute("PRAGMA table_info(entries)")}:
            database.execute("ALTER TABLE entries ADD COLUMN owner TEXT NOT NULL DEFAULT ''")
        if "owner" not in {row["name"] for row in database.execute("PRAGMA table_info(activity)")}:
            database.execute("ALTER TABLE activity RENAME TO local_activity")
            database.execute(ACTIVITY_SCHEMA)
            database.execute("""
                INSERT INTO activity (kind, key, title, detail, updated_at)
                SELECT kind, key, title, detail, updated_at FROM local_activity
            """)
            database.execute("DROP TABLE local_activity")
        database.execute("CREATE INDEX IF NOT EXISTS entries_owner_updated ON entries (owner, updated_at)")


def entry(row):
    if row is None:
        return None
    data = dict(row)
    data.pop("owner")
    data["snapshot"] = json.loads(data["snapshot"])
    return data


def list_entries(owner=""):
    with connection() as database:
        return [entry(row) for row in database.execute(
            "SELECT * FROM entries WHERE owner = ? ORDER BY updated_at DESC, rowid DESC", (owner,)
        )]


def save_entry(entry_id, kind, title, notes, snapshot, owner=""):
    timestamp = now()
    with connection() as database:
        database.execute("""
            INSERT INTO entries (id, owner, kind, title, notes, snapshot, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO NOTHING
        """, (entry_id, owner, kind, title, notes, json.dumps(snapshot, allow_nan=False), timestamp, timestamp))
        return entry(database.execute("SELECT * FROM entries WHERE id = ? AND owner = ?", (entry_id, owner)).fetchone())


def edit_entry(entry_id, title, notes, owner=""):
    with connection() as database:
        current = database.execute("SELECT kind FROM entries WHERE id = ? AND owner = ?", (entry_id, owner)).fetchone()
        if current is None:
            return None
        if current["kind"] == "note" and not notes:
            raise ValueError("Write something in your research note before saving.")
        database.execute("UPDATE entries SET title = ?, notes = ?, updated_at = ? WHERE id = ? AND owner = ?",
                         (title, notes, now(), entry_id, owner))
        return entry(database.execute("SELECT * FROM entries WHERE id = ? AND owner = ?", (entry_id, owner)).fetchone())


def delete_entry(entry_id, owner=""):
    with connection() as database:
        database.execute("DELETE FROM entries WHERE id = ? AND owner = ?", (entry_id, owner))


def record_activity(kind, key, title, detail, owner=""):
    with connection() as database:
        database.execute("""
            INSERT INTO activity (owner, kind, key, title, detail, updated_at) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(owner, kind, key) DO UPDATE SET title = excluded.title,
                detail = excluded.detail, updated_at = excluded.updated_at
        """, (owner, kind, key, title, detail, now()))


def recent_activity(owner=""):
    with connection() as database:
        return {kind: [dict(row) for row in database.execute("""
            SELECT key, title, detail, updated_at FROM activity WHERE owner = ? AND kind = ? ORDER BY updated_at DESC LIMIT 3
        """, (owner, kind))] for kind in ("molecules", "experiments")}
