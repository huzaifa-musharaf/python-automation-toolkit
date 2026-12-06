#!/usr/bin/env python3
"""List the largest files in a folder, so you can see what is using disk space.

Usage:
    python find_large_files.py ~/Downloads
    python find_large_files.py ~/Downloads --top 20 --min-size 10MB
    python find_large_files.py ~/Downloads --extensions .mp4,.zip

Behaviour:
  * Walks the folder and all its subfolders, but never follows symlinks
    (a link to another folder could loop forever).
  * Files smaller than --min-size are left out. The size can be plain
    bytes (1024) or use a suffix: KB, MB or GB.
  * With --extensions, only files with one of those extensions are shown.
  * Output is sorted largest first, with sizes in a readable form
    (e.g. 2.4 MB) and the total size of the listed files at the end.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def parse_size(text: str) -> int:
    """Turn a size like "10MB", "500KB" or "1024" into a number of bytes."""
    cleaned = text.strip().upper()
    multipliers = {"KB": 1024, "MB": 1024 ** 2, "GB": 1024 ** 3, "B": 1}
    for suffix, multiplier in multipliers.items():
        if cleaned.endswith(suffix):
            number_text = cleaned[: -len(suffix)].strip()
            try:
                return int(float(number_text) * multiplier)
            except ValueError:
                raise ValueError(f"bad size: {text!r}")
    try:
        return int(cleaned)
    except ValueError:
        raise ValueError(f"bad size: {text!r}")


def format_size(size: int) -> str:
    """Turn a byte count into a readable string like "2.4 MB"."""
    if size < 1024:
        return f"{size} B"
    units = ["KB", "MB", "GB", "TB"]
    value = float(size)
    unit = "B"
    for unit in units:
        value = value / 1024
        if value < 1024:
            break
    return f"{value:.1f} {unit}"


def collect_files(folder: Path) -> list[tuple[Path, int]]:
    """Return (path, size) for every regular file under folder."""
    found = []
    for path in folder.rglob("*"):
        if path.is_symlink():
            continue
        if path.is_file():
            found.append((path, path.stat().st_size))
    return found


def largest_files(
    folder: Path,
    top: int = 10,
    min_size: int = 0,
    extensions: list[str] | None = None,
) -> list[tuple[Path, int]]:
    """Return the largest files under folder, largest first.

    Files below min_size are skipped. When extensions is given, only
    files whose suffix matches one of them (case-insensitive) are kept.
    """
    wanted = None
    if extensions is not None:
        wanted = set()
        for ext in extensions:
            ext = ext.strip().lower()
            if not ext.startswith("."):
                ext = "." + ext
            wanted.add(ext)
    files = collect_files(folder)
    kept = []
    for path, size in files:
        if size < min_size:
            continue
        if wanted is not None and path.suffix.lower() not in wanted:
            continue
        kept.append((path, size))
    kept.sort(key=lambda item: item[1], reverse=True)
    return kept[:top]


def format_report(files: list[tuple[Path, int]]) -> str:
    """Render the file list as text, with a total at the end."""
    lines = []
    total = 0
    for path, size in files:
        lines.append(f"{format_size(size):>10}  {path}")
        total += size
    lines.append(f"Total: {format_size(total)} in {len(files)} file(s)")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="List the largest files in a folder.")
    parser.add_argument("folder", type=Path, help="Folder to scan")
    parser.add_argument("--top", type=int, default=10, help="How many files to show (default: 10)")
    parser.add_argument("--min-size", default="0", help="Smallest size to show, e.g. 10MB (default: 0)")
    parser.add_argument("--extensions", help="Comma-separated extensions to include, e.g. .mp4,.zip")
    args = parser.parse_args(argv)

    if not args.folder.is_dir():
        print(f"error: folder not found: {args.folder}", file=sys.stderr)
        return 1
    if args.top < 1:
        print("error: --top must be at least 1", file=sys.stderr)
        return 1
    try:
        min_size = parse_size(args.min_size)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    extensions = None
    if args.extensions:
        extensions = [ext.strip() for ext in args.extensions.split(",") if ext.strip()]

    files = largest_files(args.folder, top=args.top, min_size=min_size, extensions=extensions)
    if not files:
        print("No files found.")
        return 0
    print(format_report(files))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
