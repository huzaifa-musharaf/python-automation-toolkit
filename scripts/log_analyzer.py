#!/usr/bin/env python3
"""Summarise a plain-text log file: count entries per level and show the
most frequent messages.

Usage:
    python log_analyzer.py app.log
    python log_analyzer.py app.log --level ERROR --top 10
    python log_analyzer.py app.log -o summary.txt

Behaviour:
  * A line counts as a log entry when it contains one of the levels
    ERROR, WARNING, INFO or DEBUG (in any case). Lines without a level
    are counted as "other" and are not shown in the top messages.
  * The message is the part of the line after the level word, so
    timestamps and logger names in front of the level do not split
    identical messages into different groups.
  * With --level, only entries of that level are counted and listed.
  * With --output, the same summary is also written to a text file.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

LEVELS = ("ERROR", "WARNING", "INFO", "DEBUG")


def parse_line(line: str) -> tuple[str, str] | None:
    """Return the (level, message) of one log line, or None if the line
    holds no recognised level.

    The level is matched as a whole word, so a word like "INFORMATION"
    does not count as INFO. The message is everything after the level.
    """
    words = line.split()
    for index, word in enumerate(words):
        upper = word.strip("[]:").upper()
        if upper in LEVELS:
            message = " ".join(words[index + 1 :]).strip()
            return upper, message
    return None


def analyse_lines(lines: list[str], level_filter: str | None = None) -> dict:
    """Count entries per level and per message from a list of log lines.

    Returns a dict with the total line count, a count per level, and a
    count per message. When level_filter is given, only entries of that
    level are counted; other lines still add to the total.
    """
    level_counts: Counter = Counter()
    message_counts: Counter = Counter()
    for line in lines:
        parsed = parse_line(line)
        if parsed is None:
            if level_filter is None:
                level_counts["OTHER"] += 1
            continue
        level, message = parsed
        if level_filter is not None and level != level_filter:
            continue
        level_counts[level] += 1
        if message:
            message_counts[message] += 1
    return {
        "total_lines": len(lines),
        "levels": dict(level_counts),
        "messages": dict(message_counts),
    }


def top_messages(message_counts: dict[str, int], count: int) -> list[tuple[str, int]]:
    """Return the most frequent messages, most frequent first.

    Ties are broken alphabetically so the order is stable.
    """
    ranked = sorted(message_counts.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:count]


def format_summary(stats: dict, top_count: int) -> str:
    """Render the analysis as a short human-readable report."""
    lines = [f"Total lines: {stats['total_lines']}", "", "Entries by level:"]
    for level in list(LEVELS) + ["OTHER"]:
        if level in stats["levels"]:
            lines.append(f"  {level}: {stats['levels'][level]}")
    lines.append("")
    lines.append(f"Most frequent messages (top {top_count}):")
    top = top_messages(stats["messages"], top_count)
    if not top:
        lines.append("  (none)")
    for message, count in top:
        lines.append(f"  {count}x  {message}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Summarise a log file by level and most frequent messages.")
    parser.add_argument("logfile", type=Path, help="Log file to analyse")
    parser.add_argument("--level", choices=list(LEVELS), default=None,
                        help="Only count entries of this level")
    parser.add_argument("--top", type=int, default=5,
                        help="How many of the most frequent messages to show (default: 5)")
    parser.add_argument("-o", "--output", type=Path, default=None,
                        help="Also write the summary to this text file")
    args = parser.parse_args(argv)

    if not args.logfile.is_file():
        print(f"error: log file not found: {args.logfile}", file=sys.stderr)
        return 1
    if args.top < 1:
        print("error: --top must be at least 1", file=sys.stderr)
        return 1

    lines = args.logfile.read_text(encoding="utf-8", errors="replace").splitlines()
    stats = analyse_lines(lines, args.level)
    summary = format_summary(stats, args.top)

    print(summary, end="")
    if args.output is not None:
        args.output.write_text(summary, encoding="utf-8")
        print(f"Summary written to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
