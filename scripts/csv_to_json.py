#!/usr/bin/env python3
"""Convert a CSV file into a JSON file holding a list of objects.

Usage:
    python csv_to_json.py customers.csv -o customers.json
    python csv_to_json.py sales.csv --numbers --key data -o sales.json

Behaviour:
  * Every CSV row becomes one JSON object, keyed by the header row.
    Empty cells become empty strings, so no data is lost.
  * With --numbers, values that look like numbers are written as
    numbers instead of strings, so 42 becomes 42 and 3.5 becomes 3.5.
    Plain text, codes with leading zeros (like "007") and dates are
    left as strings, because turning them into numbers would change
    what they mean.
  * With --key, the list is wrapped in an object under that key, for
    example {"data": [...]}, which some APIs and tools expect.
  * Without -o the JSON is printed to stdout instead of a file.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path


def convert_value(value: str) -> str | int | float:
    """Turn a CSV cell into a number when it plainly is one.

    Whole numbers become int, decimals become float. Anything else —
    text, codes with leading zeros, dates — stays a string.
    """
    if value == "":
        return ""
    if value.startswith("0") and len(value) > 1 and value[1].isdigit():
        return value
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        return value


def rows_to_records(rows: list[dict[str, str]], numbers: bool = False) -> list[dict]:
    """Turn CSV rows (dicts of strings) into JSON-ready objects.

    With numbers=False every value stays a string, exactly as the CSV
    holds it. With numbers=True numeric-looking cells are converted.
    """
    records: list[dict] = []
    for row in rows:
        record: dict = {}
        for key, value in row.items():
            if value is None:
                value = ""
            record[key] = convert_value(value) if numbers else value
        records.append(record)
    return records


def load_rows(path: Path) -> list[dict[str, str]]:
    """Read the rows out of a CSV file.

    The file must have a header row. Rows shorter than the header get
    empty strings for the missing cells; extra cells are ignored.
    """
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError("CSV file has no header row")
        rows = []
        for row in reader:
            # Extra cells beyond the header land under a None key; drop them.
            row = {key: value for key, value in row.items() if key is not None}
            if any(cell for cell in row.values() if cell):
                rows.append(row)
    if not rows:
        raise ValueError("CSV file has no data rows")
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convert a CSV file into a JSON list of objects.")
    parser.add_argument("input", type=Path, help="CSV file to convert")
    parser.add_argument("-o", "--output", type=Path, help="Output JSON path (prints to stdout when omitted)")
    parser.add_argument("--numbers", action="store_true", help="Write numeric-looking values as numbers, not strings")
    parser.add_argument("--key", help="Wrap the list in an object under this key")
    parser.add_argument("--indent", type=int, default=2, help="Spaces per indent level (default 2)")
    args = parser.parse_args(argv)

    if not args.input.is_file():
        print(f"error: input file not found: {args.input}", file=sys.stderr)
        return 1

    try:
        rows = load_rows(args.input)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    records = rows_to_records(rows, numbers=args.numbers)
    data = {args.key: records} if args.key else records
    text = json.dumps(data, indent=args.indent, ensure_ascii=False)

    if args.output is not None:
        args.output.write_text(text + "\n", encoding="utf-8")
        print(f"Converted {len(records)} rows, wrote {args.output}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
