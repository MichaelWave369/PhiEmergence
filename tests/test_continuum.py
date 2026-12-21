import json
from pathlib import Path
import sqlite3
from contextlib import closing
from tempfile import TemporaryDirectory
import unittest

from phiemergence.continuum import Journal, canonical, demo


class JournalTests(unittest.TestCase):
    def setUp(self):
        td = TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)

    def test_portable_recovery_and_conflict(self):
        original = self.root/"db"
        with Journal(original) as j:
            a = j.append("a", "question", {"status": "unresolved"})
            j.append("b", "observation", {"value": "no"}, dependencies=(a["digest"],))
            latest = j.append("a", "question", {"status": "disputed"}, supersedes=a["digest"])
            with self.assertRaisesRegex(ValueError, "STALE"):
                j.append("a", "question", {"status": "unsupported"}, supersedes=a["digest"])
            with self.assertRaisesRegex(ValueError, "INCOMPATIBLE_KIND"):
                j.append("a", "result", {}, supersedes=latest["digest"])
            raw = j.export_bytes()
        with Journal(original) as j:
            self.assertEqual(j.export_bytes(), raw)
            self.assertEqual(j.records()[0], a)
        with Journal(self.root/"restore") as j:
            self.assertEqual(j.import_bytes(raw)["records"], 3)
            self.assertEqual(j.export_bytes(), raw)
            with self.assertRaisesRegex(ValueError, "DUPLICATE_BUNDLE"):
                j.import_bytes(raw)
        with Journal(self.root/"conflict") as j:
            j.append("a", "question", {"status": "contradictory"})
            with self.assertRaisesRegex(ValueError, "CONFLICTING_OR_STALE"):
                j.import_bytes(raw)
            self.assertEqual(j.verify()["records"], 1)

    def test_transaction_failure_rolls_back_entire_import(self):
        with Journal(self.root/"sender") as j:
            j.append("a", "question", {})
            j.append("b", "experiment", {})
            raw = j.export_bytes()
        path = self.root/"receiver"
        with Journal(path) as j:
            j.db.execute("CREATE TRIGGER interrupt BEFORE INSERT ON journal WHEN NEW.seq=2 "
                         "BEGIN SELECT RAISE(ABORT,'fixture interruption'); END")
            with self.assertRaisesRegex(sqlite3.IntegrityError, "fixture interruption"):
                j.import_bytes(raw)
            self.assertEqual(j.verify()["records"], 0)
            j.db.execute("DROP TRIGGER interrupt")
        with Journal(path) as j:
            self.assertEqual(j.verify()["records"], 0)
            j.import_bytes(raw)
            self.assertEqual(j.verify()["records"], 2)

    def test_schema_migration_preserves_bytes_and_bad_migration_refuses(self):
        for corrupt in (False, True):
            path = self.root/str(corrupt)
            with Journal(path) as j:
                j.append("a", "question", {"original": True})
                expected = j.export_bytes()
                j.db.execute("DROP INDEX journal_digest")
                j.db.execute("PRAGMA user_version=1")
                if corrupt:
                    j.db.execute("UPDATE journal SET digest=?", ("0"*64,))
            if corrupt:
                with self.assertRaises(ValueError):
                    Journal(path)
                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 1)
                    self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE name='journal_digest'").fetchone())
            else:
                with Journal(path) as j:
                    self.assertEqual(j.db.execute("PRAGMA user_version").fetchone()[0], 2)
                    self.assertEqual(j.export_bytes(), expected)

    def test_rejects_malformed_or_tampered(self):
        with Journal(self.root/"seed") as j:
            with self.assertRaises(ValueError):
                j.append("x", "observation", {}, dependencies=("0"*64,))
            j.append("a", "question", {})
            raw = j.export_bytes()
        with Journal(self.root/"import") as j:
            b = json.loads(raw)
            b["body"]["records"][0]["content"]["forged"] = True
            for data in (canonical(b), b'{"body":{},"body":{}}'):
                with self.assertRaises(ValueError):
                    j.import_bytes(data)
            self.assertEqual(j.verify()["records"], 0)
        self.assertEqual(demo(), demo())
