import csv
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from sqlite_table_exporter import export_table


class SQLiteExporterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.database = self.root / "sample.sqlite"
        db = sqlite3.connect(self.database)
        try:
            db.execute('CREATE TABLE "odd""table" (id INTEGER, label TEXT, data BLOB)')
            db.execute('INSERT INTO "odd""table" VALUES (?, ?, ?)', (1, "hello, world", b"\x00\x01"))
            db.commit()
        finally:
            db.close()

    def tearDown(self):
        self.temp.cleanup()

    def test_export_csv(self):
        output = self.root / "out.csv"
        self.assertEqual(export_table(self.database, 'odd"table', output, "csv"), 1)
        with output.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.reader(stream))
        self.assertEqual(rows, [["id", "label", "data"], ["1", "hello, world", "base64:AAE="]])

    def test_export_json(self):
        output = self.root / "out.json"
        self.assertEqual(export_table(self.database, 'odd"table', output, "json"), 1)
        row = json.loads(output.read_text(encoding="utf-8"))[0]
        self.assertEqual(row["label"], "hello, world")
        self.assertEqual(row["data"], {"$blob_base64": "AAE="})

    def test_missing_table_rejected(self):
        with self.assertRaises(ValueError):
            export_table(self.database, "missing", self.root / "x.csv", "csv")

    def test_database_is_not_modified(self):
        before = self.database.read_bytes()
        export_table(self.database, 'odd"table', self.root / "out.json", "json")
        self.assertEqual(self.database.read_bytes(), before)

    def test_cannot_overwrite_database(self):
        with self.assertRaises(ValueError):
            export_table(self.database, 'odd"table', self.database, "json")

    def test_view_supported(self):
        db = sqlite3.connect(self.database)
        try:
            db.execute('CREATE VIEW sample_view AS SELECT id, label FROM "odd""table"')
            db.commit()
        finally:
            db.close()
        output = self.root / "view.json"
        self.assertEqual(export_table(self.database, "sample_view", output, "json"), 1)
        self.assertEqual(json.loads(output.read_text())[0]["id"], 1)

    def test_invalid_format_rejected(self):
        with self.assertRaises(ValueError):
            export_table(self.database, 'odd"table', self.root / "out", "xml")

    def test_nonexistent_database_rejected(self):
        with self.assertRaises((ValueError, FileNotFoundError)):
            export_table(self.root / "missing.db", "x", self.root / "out", "csv")


if __name__ == "__main__":
    unittest.main()
