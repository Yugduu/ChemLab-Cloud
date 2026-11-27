import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from backend import workspace


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.database = Path(folder) / "workspace.sqlite3"
        self.enterContext(patch.object(workspace, "DATABASE", self.database))

    def test_legacy_database_keeps_notes_and_activity(self):
        with closing(sqlite3.connect(self.database)) as database, database:
            database.executescript("""
                CREATE TABLE entries (id TEXT PRIMARY KEY, kind TEXT, title TEXT, notes TEXT,
                                      snapshot TEXT, created_at TEXT, updated_at TEXT);
                CREATE TABLE activity (kind TEXT, key TEXT, title TEXT, detail TEXT, updated_at TEXT,
                                        PRIMARY KEY (kind, key));
                INSERT INTO entries VALUES ('old', 'note', 'Saved note', 'My observation', '{}', 'a', 'a');
                INSERT INTO activity VALUES ('molecules', 'water', 'Water', 'H2O', 'a');
            """)
        workspace.initialize()
        workspace.initialize()

        self.assertEqual(workspace.list_entries()[0]["notes"], "My observation")
        self.assertEqual(workspace.recent_activity()["molecules"][0]["key"], "water")
        self.assertEqual(workspace.list_entries("visitor"), [])
        self.assertEqual(workspace.recent_activity("visitor")["molecules"], [])

    def test_visitors_have_separate_notebooks_and_activity(self):
        workspace.initialize()
        saved = workspace.save_entry("id", "note", "Test", "My note", {}, owner="visitor-one")
        self.assertEqual(workspace.save_entry("id", "note", "Test", "My note", {}, owner="visitor-one"), saved)
        self.assertIsNone(workspace.save_entry("id", "note", "Test", "Other note", {}, owner="visitor-two"))
        self.assertIsNone(workspace.edit_entry("id", "Edit", "Other text", owner="visitor-two"))
        workspace.delete_entry("id", owner="visitor-two")
        self.assertEqual(workspace.list_entries("visitor-two"), [])
        self.assertEqual(workspace.list_entries("visitor-one"), [saved])

        workspace.record_activity("experiments", "ph", "Acid–base pH", "pH 1", owner="visitor-one")
        workspace.record_activity("experiments", "ph", "Acid–base pH", "pH 7", owner="visitor-two")
        self.assertEqual(workspace.recent_activity("visitor-one")["experiments"][0]["detail"], "pH 1")
        self.assertEqual(workspace.recent_activity("visitor-two")["experiments"][0]["detail"], "pH 7")
