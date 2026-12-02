#!/usr/bin/env python3
"""Print quick summary stats for each column of a CSV file.

Usage:
    python csv_column_stats.py sales.csv
    python csv_column_stats.py sales.csv --columns amount,quantity
    python csv_column_stats.py sales.csv -o stats.csv

Behaviour:
  * A column counts as numeric when every non-empty value in it parses
    as a number. Empty cells are ignored, not treated as zero.
  * Numeric columns report count, minimum, maximum and mean.
  * Text columns report only how many non-empty values they hold, so a
    mixed column (numbers plus words) is reported as text rather than
    crashing or silently dropping the words.
  * With --output, the same summary is also written as a CSV file.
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


def parse_number(text: str) -> float | None:
    """Return the value as a float, or None when it is not a number."""
    stripped = text.strip()
    if stripped == "":
        return None
    try:
        return float(stripped)
    except ValueError:
        return None


def column_stats(
    headers: list[str], rows: list[dict[str, str]], wanted: list[str] | None = None
) -> list[dict[str, str]]:
    """Work out the summary stats for each column.

    Returns one small dict per column with keys: column, kind, count,
    min, max and mean. For text columns min, max and mean are empty.
    When wanted is given, only those columns are included.
    """
    stats = []
    for header in headers:
        if wanted is not None and header not in wanted:
            continue
        values = []
        non_empty = 0
        is_numeric = True
        for row in rows:
            cell = row.get(header) or ""
            if cell.strip() == "":
                continue
            non_empty += 1
            number = parse_number(cell)
            if number is None:
                is_numeric = False
            else:
                values.append(number)
        if is_numeric and values:
            stats.append({
                "column": header,
                "kind": "numeric",
                "count": str(len(values)),
                "min": str(min(values)),
                "max": str(max(values)),
                "mean": str(round(sum(values) / len(values), 2)),
            })
        else:
            stats.append({
                "column": header,
                "kind": "text",
                "count": str(non_empty),
                "min": "",
                "max": "",
                "mean": "",
            })
    return stats


def format_summary(stats: list[dict[str, str]]) -> str:
    """Render the stats as plain text, one line per column."""
    lines = []
    for item in stats:
        if item["kind"] == "numeric":
            lines.append(
                f"{item['column']}: {item['count']} values, "
                f"min {item['min']}, max {item['max']}, mean {item['mean']}"
            )
        else:
            lines.append(f"{item['column']}: text, {item['count']} non-empty values")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Print summary stats for each column of a CSV file.")
    parser.add_argument("input", type=Path, help="CSV file to summarise")
    parser.add_argument("--columns", help="Comma-separated column names to include (default: all columns)")
    parser.add_argument("-o", "--output", type=Path, help="Also write the summary as a CSV file")
    args = parser.parse_args(argv)

    if not args.input.is_file():
        print(f"error: input file not found: {args.input}", file=sys.stderr)
        return 1

    try:
        headers, rows = read_csv(args.input)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    wanted = None
    if args.columns:
        wanted = [name.strip() for name in args.columns.split(",")]
        unknown = [name for name in wanted if name not in headers]
        if unknown:
            print(f"error: unknown column(s): {', '.join(unknown)}", file=sys.stderr)
            return 1

    stats = column_stats(headers, rows, wanted)
    print(format_summary(stats))

    if args.output is not None:
        with args.output.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=["column", "kind", "count", "min", "max", "mean"])
            writer.writeheader()
            writer.writerows(stats)
        print(f"Wrote summary to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
