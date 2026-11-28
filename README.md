# SQLite Table Exporter

Export one SQLite table or view to CSV or JSON. The database is opened with SQLite read-only mode; the selected identifier is quoted safely and verified against the schema before querying.

## Requirements

- Python 3.11 or later
- Uses the standard-library `sqlite3` module
- No network access

## Usage

```powershell
py sqlite_table_exporter.py app.db users users.csv --format csv
py sqlite_table_exporter.py app.db users users.json --format json
```

CSV output includes a header; BLOB values are written as `base64:...`. JSON output is an array of row objects; SQLite BLOB values are represented as `{"$blob_base64":"..."}`. The output path may not overwrite the database. Missing tables, invalid formats, and I/O errors return exit code `2`.

## Tests

```powershell
py -3.12 -m unittest discover -s tests -v
py -3.11 -m unittest discover -s tests -v
```

## License

MIT. See [LICENSE](LICENSE).
