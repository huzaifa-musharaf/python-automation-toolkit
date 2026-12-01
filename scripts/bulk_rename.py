#!/usr/bin/env python3
"""Rename many files in a folder in one go, with a dry-run preview first.

Usage:
    python bulk_rename.py ~/Downloads --find IMG_ --replace photo_
    python bulk_rename.py ~/Photos --prefix holiday- --dry-run
    python bulk_rename.py ~/Scans --suffix -final --number 1
    python bulk_rename.py ~/Docs --find " " --replace "_" --extensions txt,md

Behaviour:
  * Only files directly inside the folder are renamed, never subfolders.
  * --find/--replace swaps one piece of text in every file name.
  * --prefix and --suffix are added to the name before the extension.
  * --number N adds a running number (001, 002, ...) before the extension,
    counting in alphabetical order of the current file names.
  * A rename is skipped when its new name already exists, so no file is
    ever overwritten. Files whose name would not change are left alone.
  * With --dry-run, nothing is renamed: it only prints what would happen.
  * Hidden files (names starting with a dot) are skipped.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def list_files(folder: Path, extensions: set[str] | None) -> list[Path]:
    """Return the visible files directly inside folder, sorted by name."""
    found: list[Path] = []
    for path in sorted(folder.iterdir()):
        if not path.is_file():
            continue
        if path.name.startswith("."):
            continue
        if extensions and path.suffix.lstrip(".").lower() not in extensions:
            continue
        found.append(path)
    return found


def build_new_name(
    name: str,
    find: str,
    replace: str,
    prefix: str,
    suffix: str,
    number: int | None,
) -> str:
    """Work out the new name for one file, leaving its extension in place."""
    stem = Path(name).stem
    extension = Path(name).suffix
    if find:
        stem = stem.replace(find, replace)
    if prefix:
        stem = prefix + stem
    if suffix:
        stem = stem + suffix
    if number is not None:
        stem = stem + "-" + str(number).zfill(3)
    return stem + extension


def plan_renames(
    files: list[Path],
    find: str,
    replace: str,
    prefix: str,
    suffix: str,
    number_start: int | None,
) -> list[tuple[Path, Path]]:
    """Return the (old, new) pairs for every file whose name would change."""
    plans: list[tuple[Path, Path]] = []
    number = number_start
    for path in files:
        new_name = build_new_name(path.name, find, replace, prefix, suffix, number)
        if number is not None:
            number += 1
        if new_name == path.name:
            continue
        new_path = path.with_name(new_name)
        if new_path.exists():
            print(f"Skipping {path.name}: {new_name} already exists.")
            continue
        plans.append((path, new_path))
    return plans


def apply_renames(plans: list[tuple[Path, Path]], dry_run: bool) -> int:
    """Rename (or preview) every planned file. Returns how many were done."""
    for old_path, new_path in plans:
        if dry_run:
            print(f"Would rename: {old_path.name} -> {new_path.name}")
        else:
            old_path.rename(new_path)
            print(f"Renamed: {old_path.name} -> {new_path.name}")
    return len(plans)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Rename many files in a folder in one go."
    )
    parser.add_argument("folder", type=Path, help="Folder holding the files.")
    parser.add_argument("--find", default="", help="Text to replace in file names.")
    parser.add_argument("--replace", default="", help="Replacement text.")
    parser.add_argument("--prefix", default="", help="Text to add at the start.")
    parser.add_argument("--suffix", default="", help="Text to add at the end.")
    parser.add_argument(
        "--number",
        type=int,
        default=None,
        metavar="N",
        help="Add running numbers starting at N (001, 002, ...).",
    )
    parser.add_argument(
        "--extensions",
        default=None,
        help="Only rename these extensions, e.g. txt,md (default: all).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only show what would be renamed, without renaming anything.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not args.folder.is_dir():
        print(f"Error: {args.folder} is not a folder.", file=sys.stderr)
        return 1
    if not args.find and not args.prefix and not args.suffix and args.number is None:
        print(
            "Error: give at least one of --find, --prefix, --suffix or --number.",
            file=sys.stderr,
        )
        return 1
    extensions = None
    if args.extensions:
        extensions = {part.strip().lower() for part in args.extensions.split(",")}
    files = list_files(args.folder, extensions)
    plans = plan_renames(
        files, args.find, args.replace, args.prefix, args.suffix, args.number
    )
    count = apply_renames(plans, args.dry_run)
    if args.dry_run:
        print(f"{count} file(s) would be renamed.")
    else:
        print(f"{count} file(s) renamed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
