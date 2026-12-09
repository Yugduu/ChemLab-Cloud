import json
import os
import sqlite3
import ssl
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, unquote, urlsplit

DATABASE = Path(os.environ.get("CHEMLAB_DB_PATH") or Path.home().joinpath(".chemlab-cloud", "workspace.sqlite3")).expanduser()
_postgres_url = None
_postgres_initialized = False
_initialize_lock = Lock()
ENTRY_SCHEMA = """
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
"""
ENTRY_INDEX = "CREATE INDEX IF NOT EXISTS entries_owner_updated ON entries (owner, updated_at)"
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


def configure_postgres(url):
    global _postgres_url
    if not url:
        raise RuntimeError("Connect a Postgres database and set DATABASE_URL in the Vercel project.")
    _postgres_url = url


@contextmanager
def postgres_connection():
    from pg8000.dbapi import connect

    url = urlsplit(_postgres_url)
    local_test = url.hostname in {"localhost", "127.0.0.1"} and parse_qs(url.query).get("sslmode") == ["disable"]
    with closing(connect(
        user=unquote(url.username or ""), password=unquote(url.password or ""), host=url.hostname,
        port=url.port or 5432, database=unquote(url.path.removeprefix("/")), timeout=8,
        ssl_context=False if local_test else ssl.create_default_context(),
    )) as database:
        yield database
        database.commit()


def initialize_postgres():
    global _postgres_initialized
    with _initialize_lock:
        if _postgres_initialized:
            return
        with postgres_connection() as database:
            with closing(database.cursor()) as cursor:
                cursor.execute("SELECT pg_advisory_xact_lock(820318410)")
                cursor.execute(ENTRY_SCHEMA)
                cursor.execute(ACTIVITY_SCHEMA)
                cursor.execute(ENTRY_INDEX)
        _postgres_initialized = True


@contextmanager
def connection():
    if _postgres_url:
        if not _postgres_initialized:
            initialize_postgres()
        with postgres_connection() as database:
            def execute(query, args=()):
                with closing(database.cursor()) as cursor:
                    cursor.execute(query.replace("?", "%s"), args)
                    if cursor.description is None:
                        return iter(())
                    keys = [column[0] for column in cursor.description]
                    return (dict(zip(keys, row)) for row in cursor.fetchall())

            yield execute
        return
    database = sqlite3.connect(DATABASE, timeout=8)
    database.row_factory = sqlite3.Row
    try:
        with database:
            yield database.execute
    finally:
        database.close()


def initialize():
    if _postgres_url:
        initialize_postgres()
        return
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    with connection() as execute:
        execute("PRAGMA journal_mode = WAL")
        execute("BEGIN IMMEDIATE")
        execute(ENTRY_SCHEMA)
        execute(ACTIVITY_SCHEMA)
        if "owner" not in {row["name"] for row in execute("PRAGMA table_info(entries)")}:
            execute("ALTER TABLE entries ADD COLUMN owner TEXT NOT NULL DEFAULT ''")
        if "owner" not in {row["name"] for row in execute("PRAGMA table_info(activity)")}:
            execute("ALTER TABLE activity RENAME TO local_activity")
            execute(ACTIVITY_SCHEMA)
            execute("""
                INSERT INTO activity (kind, key, title, detail, updated_at)
                SELECT kind, key, title, detail, updated_at FROM local_activity
            """)
            execute("DROP TABLE local_activity")
        execute(ENTRY_INDEX)


def entry(row):
    if row is None:
        return None
    data = dict(row)
    data.pop("owner")
    data["snapshot"] = json.loads(data["snapshot"])
    return data


def list_entries(owner=""):
    order = "created_at DESC, id DESC" if _postgres_url else "rowid DESC"
    with connection() as execute:
        return [entry(row) for row in execute(
            f"SELECT * FROM entries WHERE owner = ? ORDER BY updated_at DESC, {order}", (owner,)
        )]


def save_entry(entry_id, kind, title, notes, snapshot, owner=""):
    timestamp = now()
    with connection() as execute:
        execute("""
            INSERT INTO entries (id, owner, kind, title, notes, snapshot, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO NOTHING
        """, (entry_id, owner, kind, title, notes, json.dumps(snapshot, allow_nan=False), timestamp, timestamp))
        return entry(next(execute("SELECT * FROM entries WHERE id = ? AND owner = ?", (entry_id, owner)), None))


def edit_entry(entry_id, title, notes, owner=""):
    with connection() as execute:
        current = next(execute("SELECT kind FROM entries WHERE id = ? AND owner = ?", (entry_id, owner)), None)
        if current is None:
            return None
        if current["kind"] == "note" and not notes:
            raise ValueError("Write something in your research note before saving.")
        execute("UPDATE entries SET title = ?, notes = ?, updated_at = ? WHERE id = ? AND owner = ?",
                         (title, notes, now(), entry_id, owner))
        return entry(next(execute("SELECT * FROM entries WHERE id = ? AND owner = ?", (entry_id, owner)), None))


def delete_entry(entry_id, owner=""):
    with connection() as execute:
        execute("DELETE FROM entries WHERE id = ? AND owner = ?", (entry_id, owner))


def record_activity(kind, key, title, detail, owner=""):
    with connection() as execute:
        execute("""
            INSERT INTO activity (owner, kind, key, title, detail, updated_at) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(owner, kind, key) DO UPDATE SET title = excluded.title,
                detail = excluded.detail, updated_at = excluded.updated_at
        """, (owner, kind, key, title, detail, now()))


def recent_activity(owner=""):
    with connection() as execute:
        return {kind: [dict(row) for row in execute("""
            SELECT key, title, detail, updated_at FROM activity WHERE owner = ? AND kind = ? ORDER BY updated_at DESC LIMIT 3
        """, (owner, kind))] for kind in ("molecules", "experiments")}
