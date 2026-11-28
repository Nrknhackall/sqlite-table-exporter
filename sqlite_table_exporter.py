"""Export a SQLite table or view to CSV or JSON through a read-only connection."""

from __future__ import annotations

import argparse
import base64
import csv
import json
import sqlite3
import sys
from pathlib import Path


def _read_table(database: Path, table: str) -> tuple[list[str], list[tuple]]:
    database = database.resolve(strict=True)
    if not database.is_file():
        raise ValueError("database path must be a file")
    uri = database.as_uri() + "?mode=ro"
    try:
        connection = sqlite3.connect(uri, uri=True)
        try:
            found = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name = ? AND name NOT LIKE 'sqlite_%'",
                (table,),
            ).fetchone()
            if not found:
                raise ValueError(f"table or view not found: {table}")
            escaped = table.replace('"', '""')
            cursor = connection.execute(f'SELECT * FROM "{escaped}"')
            columns = [item[0] for item in cursor.description or ()]
            rows = cursor.fetchall()
            cursor.close()
            return columns, rows
        finally:
            connection.close()
    except sqlite3.Error as exc:
        raise ValueError(f"SQLite read failed: {exc}") from exc


def _json_value(value):
    if isinstance(value, bytes):
        return {"$blob_base64": base64.b64encode(value).decode("ascii")}
    return value


def _csv_value(value):
    if isinstance(value, bytes):
        return "base64:" + base64.b64encode(value).decode("ascii")
    return value


def export_table(database: Path, table: str, output: Path, format_name: str) -> int:
    columns, rows = _read_table(database, table)
    if output.resolve() == database.resolve():
        raise ValueError("output file must not overwrite the database")
    output.parent.mkdir(parents=True, exist_ok=True)
    if format_name == "json":
        records = [{column: _json_value(value) for column, value in zip(columns, row)} for row in rows]
        output.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    elif format_name == "csv":
        with output.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(columns)
            writer.writerows([_csv_value(value) for value in row] for row in rows)
    else:
        raise ValueError("format must be csv or json")
    return len(rows)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Export one SQLite table or view without modifying the database.")
    parser.add_argument("database", type=Path)
    parser.add_argument("table")
    parser.add_argument("output", type=Path)
    parser.add_argument("--format", choices=("csv", "json"), required=True)
    args = parser.parse_args(argv)
    try:
        count = export_table(args.database, args.table, args.output, args.format)
    except (OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps({"ok": True, "rows": count, "output": str(args.output), "format": args.format}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
