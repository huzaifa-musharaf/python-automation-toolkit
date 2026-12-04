#!/usr/bin/env python3
"""Split a large CSV file into smaller files of N rows each.

Usage:
    python csv_split.py big.csv --rows-per-file 1000
    python csv_split.py big.csv --rows-per-file 500 --output-prefix chunk

Behaviour:
  * Every part file repeats the header row, so each part is a valid
    CSV on its own and can be opened or processed separately.
  * Part files are named <prefix>_1.csv, <prefix>_2.csv, and so on.
    Without --output-prefix, the prefix is the input file's name
    without its extension, plus "_part".
  * The last part simply holds whatever rows are left, even if that
    is fewer than --rows-per-file.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path


def split_rows(rows: list[dict[str, str]], chunk_size: int) -> list[list[dict[str, str]]]:
    """Cut a list of rows into chunks of at most chunk_size rows each.

    The final chunk holds the leftover rows when the total does not
    divide evenly. An empty row list gives no chunks at all.
    """
    chunks: list[list[dict[str, str]]] = []
    for start in range(0, len(rows), chunk_size):
        chunks.append(rows[start:start + chunk_size])
    return chunks


def part_filename(prefix: str, index: int, start_at: int = 1) -> str:
    """Build one part file name, e.g. part_filename("chunk", 0) -> "chunk_1.csv"."""
    return f"{prefix}_{index + start_at}.csv"


def write_part(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    """Write one part file: the header row followed by its rows."""
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Split a CSV file into smaller files of N rows each.")
    parser.add_argument("input", type=Path, help="CSV file to split")
    parser.add_argument("--rows-per-file", type=int, default=1000,
                        help="Maximum rows in each part file (default: 1000)")
    parser.add_argument("--output-prefix", type=str, default=None,
                        help="Prefix for part files (default: <input name>_part)")
    parser.add_argument("--start-at", type=int, default=1,
                        help="Number of the first part file (default: 1)")
    args = parser.parse_args(argv)

    if args.rows_per_file < 1:
        print("error: --rows-per-file must be at least 1", file=sys.stderr)
        return 1
    if args.start_at < 1:
        print("error: --start-at must be at least 1", file=sys.stderr)
        return 1
    if not args.input.is_file():
        print(f"error: input file not found: {args.input}", file=sys.stderr)
        return 1

    with args.input.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            print(f"error: {args.input} has no header row", file=sys.stderr)
            return 1
        fieldnames = reader.fieldnames
        rows = [dict(row) for row in reader]

    prefix = args.output_prefix or f"{args.input.stem}_part"
    chunks = split_rows(rows, args.rows_per_file)
    for index, chunk in enumerate(chunks):
        path = Path(part_filename(prefix, index, args.start_at))
        write_part(path, fieldnames, chunk)

    print(f"Split {len(rows)} rows into {len(chunks)} files: "
          f"{part_filename(prefix, 0, args.start_at)}"
          + (f" to {part_filename(prefix, len(chunks) - 1, args.start_at)}" if len(chunks) > 1 else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
