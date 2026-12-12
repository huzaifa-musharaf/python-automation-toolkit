#!/usr/bin/env python3
"""Summarise a plain-text file: lines, words, characters and most common words.

Usage:
    python text_stats.py notes.txt
    python text_stats.py report.txt --top 20 --min-length 4 -o summary.txt

Behaviour:
  * Counts lines (including blank ones), words, characters and blank lines.
  * Words are sequences of letters, digits and apostrophes, so "don't"
    counts as one word and punctuation around a word is ignored.
  * Words are counted case-insensitively ("The" and "the" are the same
    word), because a frequency list is more useful that way.
  * The most common words are listed first. With --min-length, short
    words (like "a" or "to") are left out of that list.
  * With -o, the summary is written to a file as well as printed.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path


def count_words(text: str) -> list[str]:
    """Return the words in text, lowercased, in the order they appear."""
    return re.findall(r"[A-Za-z0-9']+", text.lower())


def analyse_text(text: str) -> dict:
    """Count lines, words, characters and blank lines in text.

    Returns a dict with the counts plus a Counter of every word.
    """
    lines = text.splitlines()
    words = count_words(text)
    blank_lines = 0
    for line in lines:
        if line.strip() == "":
            blank_lines += 1
    average = 0.0
    if lines:
        average = len(words) / len(lines)
    return {
        "lines": len(lines),
        "words": len(words),
        "characters": len(text),
        "blank_lines": blank_lines,
        "average_words_per_line": average,
        "word_counts": Counter(words),
    }


def top_words(word_counts: Counter, top: int = 10, min_length: int = 1) -> list[tuple[str, int]]:
    """Return the most common words, most frequent first.

    Words shorter than min_length are skipped. Ties are broken
    alphabetically so the order is the same every time.
    """
    kept = []
    for word, count in word_counts.items():
        if len(word) >= min_length:
            kept.append((word, count))
    kept.sort(key=lambda item: (-item[1], item[0]))
    return kept[:top]


def format_summary(stats: dict, common: list[tuple[str, int]]) -> str:
    """Render the stats and the most common words as text."""
    lines = [
        f"Lines: {stats['lines']}",
        f"Words: {stats['words']}",
        f"Characters: {stats['characters']}",
        f"Blank lines: {stats['blank_lines']}",
        f"Average words per line: {stats['average_words_per_line']:.1f}",
        "",
        "Most common words:",
    ]
    if not common:
        lines.append("  (none)")
    for word, count in common:
        lines.append(f"  {word}: {count}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Summarise a plain-text file.")
    parser.add_argument("file", type=Path, help="Text file to summarise")
    parser.add_argument("--top", type=int, default=10, help="How many common words to show (default: 10)")
    parser.add_argument("--min-length", type=int, default=1, help="Shortest word to include in the common-words list (default: 1)")
    parser.add_argument("-o", "--output", type=Path, help="Also write the summary to this file")
    args = parser.parse_args(argv)

    if not args.file.is_file():
        print(f"error: file not found: {args.file}", file=sys.stderr)
        return 1
    if args.top < 1:
        print("error: --top must be at least 1", file=sys.stderr)
        return 1
    if args.min_length < 1:
        print("error: --min-length must be at least 1", file=sys.stderr)
        return 1

    text = args.file.read_text(encoding="utf-8", errors="replace")
    stats = analyse_text(text)
    common = top_words(stats["word_counts"], top=args.top, min_length=args.min_length)
    summary = format_summary(stats, common)
    print(summary)
    if args.output is not None:
        args.output.write_text(summary + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
