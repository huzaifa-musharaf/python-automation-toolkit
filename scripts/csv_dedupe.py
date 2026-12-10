#!/usr/bin/env python3
"""Remove duplicate rows from a CSV file.

Usage:
    python csv_dedupe.py customers.csv -o unique.csv
    python csv_dedupe.py signups.csv -o unique.csv --column email --keep last
    python csv_dedupe.py orders.csv --column order_id --ignore-case --dry-run

Behaviour:
  * By default, rows that are identical in every column count as
    duplicates.
  * With --column, only that column decides: rows sharing the same value
    in the column count as duplicates, whatever the other columns hold.
    This is the usual case for exported mailing lists or order exports,
    where one email or order id should appear only once.
  * --keep first (the default) keeps the first copy of each duplicate
    group; --keep last keeps the last copy instead, which is handy when
    later rows hold corrected data.
  * --ignore-case compares the dedupe key without case, so
    "Ada@example.com" and "ada@example.com" count as the same value.
  * Without -o the deduped CSV is written to stdout; --dry-run prints
    how many rows would be removed and writes nothing.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    """Read one CSV file and return its header row and its rows."""
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError(f"{path} has no header row")
        rows = [dict(row) for row in reader]
    return reader.fieldnames, rows


def row_key(row: dict[str, str], column: str | None, ignore_case: bool) -> str:
    """Build the value that decides whether two rows are duplicates.

    With a column, the key is just that column's value. Without one, the
    key joins every value in the row, so only fully identical rows match.
    The "\x00" separator keeps values from running together into a false
    match (for example "a" + "bc" versus "ab" + "c").
    """
    if column is None:
        values = [row.get(name, "") for name in row]
    else:
        values = [row[column]]
    key = "\x00".join(values)
    if ignore_case:
        key = key.lower()
    return key


def dedupe_rows(
    rows: list[dict[str, str]],
    column: str | None = None,
    keep: str = "first",
    ignore_case: bool = False,
) -> tuple[list[dict[str, str]], int]:
    """Return the rows with duplicates removed, and how many were removed.

    Keeping the first copy walks the rows in order and keeps the first
    time each key appears. Keeping the last copy walks backwards and
    keeps the first time each key appears from the end, then flips the
    result back round, so the kept rows stay in their original order.
    """
    if keep == "last":
        ordered = list(reversed(rows))
    else:
        ordered = list(rows)

    seen: set[str] = set()
    kept: list[dict[str, str]] = []
    for row in ordered:
        key = row_key(row, column, ignore_case)
        if key in seen:
            continue
        seen.add(key)
        kept.append(row)

    if keep == "last":
        kept.reverse()
    return kept, len(rows) - len(kept)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Remove duplicate rows from a CSV file.")
    parser.add_argument("input", type=Path, help="CSV file to dedupe")
    parser.add_argument("-o", "--output", type=Path, help="Output CSV path (prints to stdout when omitted)")
    parser.add_argument("--column", help="Only this column decides duplicates (whole row when omitted)")
    parser.add_argument("--keep", choices=["first", "last"], default="first",
                        help="Which copy of each duplicate group to keep (default: first)")
    parser.add_argument("--ignore-case", action="store_true",
                        help="Compare the dedupe key without case")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print how many rows would be removed and write nothing")
    args = parser.parse_args(argv)

    if not args.input.is_file():
        print(f"error: input file not found: {args.input}", file=sys.stderr)
        return 1

    try:
        fieldnames, rows = read_csv(args.input)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.column is not None and args.column not in fieldnames:
        print(f"error: column not found in CSV: {args.column}", file=sys.stderr)
        return 1

    kept, removed = dedupe_rows(rows, args.column, args.keep, args.ignore_case)
    word = "row" if removed == 1 else "rows"

    if args.dry_run:
        print(f"Would remove {removed} duplicate {word} out of {len(rows)}")
        return 0

    if args.output is not None:
        with args.output.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(kept)
        print(f"Removed {removed} duplicate {word}, wrote {len(kept)} rows to {args.output}")
    else:
        writer = csv.DictWriter(sys.stdout, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(kept)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
