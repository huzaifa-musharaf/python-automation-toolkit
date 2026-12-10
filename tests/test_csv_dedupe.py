"""Tests for the deduping logic in scripts/csv_dedupe.py."""

import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from csv_dedupe import dedupe_rows, main, read_csv, row_key  # noqa: E402


def sample_rows():
    return [
        {"name": "Alice", "email": "alice@example.com"},
        {"name": "Bob", "email": "bob@example.com"},
        {"name": "Alice", "email": "alice@example.com"},
        {"name": "Alicia", "email": "alice@example.com"},
    ]


def test_identical_rows_are_removed_by_default():
    kept, removed = dedupe_rows(sample_rows())
    assert [row["name"] for row in kept] == ["Alice", "Bob", "Alicia"]
    assert removed == 1


def test_dedupe_on_column_keeps_first_copy_by_default():
    kept, removed = dedupe_rows(sample_rows(), column="email")
    assert [row["name"] for row in kept] == ["Alice", "Bob"]
    assert removed == 2


def test_dedupe_on_column_keeps_last_copy_when_asked():
    kept, removed = dedupe_rows(sample_rows(), column="email", keep="last")
    assert [row["name"] for row in kept] == ["Bob", "Alicia"]
    assert removed == 2


def test_keep_last_preserves_original_row_order():
    rows = [
        {"id": "1", "note": "old"},
        {"id": "2", "note": "only"},
        {"id": "1", "note": "new"},
    ]
    kept, _removed = dedupe_rows(rows, column="id", keep="last")
    assert [row["note"] for row in kept] == ["only", "new"]


def test_ignore_case_treats_same_email_as_duplicate():
    rows = [
        {"email": "Ada@example.com"},
        {"email": "ada@example.com"},
    ]
    _kept, removed = dedupe_rows(rows, column="email")
    assert removed == 0
    _kept, removed = dedupe_rows(rows, column="email", ignore_case=True)
    assert removed == 1


def test_no_duplicates_removes_nothing():
    kept, removed = dedupe_rows([{"a": "1"}, {"a": "2"}])
    assert len(kept) == 2
    assert removed == 0


def test_row_key_joins_values_without_false_matches():
    first = {"a": "x", "b": "yz"}
    second = {"a": "xy", "b": "z"}
    assert row_key(first, None, False) != row_key(second, None, False)


def test_main_writes_deduped_csv(tmp_path, capsys):
    source = tmp_path / "in.csv"
    source.write_text("name,email\nAlice,alice@example.com\nBob,bob@example.com\nAlice,alice@example.com\n")
    output = tmp_path / "out.csv"
    assert main([str(source), "-o", str(output), "--column", "email"]) == 0
    with output.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert [row["name"] for row in rows] == ["Alice", "Bob"]
    assert "Removed 1 duplicate row" in capsys.readouterr().out


def test_main_dry_run_writes_nothing(tmp_path, capsys):
    source = tmp_path / "in.csv"
    source.write_text("name\nAlice\nAlice\n")
    output = tmp_path / "out.csv"
    assert main([str(source), "-o", str(output), "--dry-run"]) == 0
    assert not output.exists()
    assert "Would remove 1 duplicate row" in capsys.readouterr().out


def test_main_rejects_unknown_column(tmp_path):
    source = tmp_path / "in.csv"
    source.write_text("name\nAlice\n")
    assert main([str(source), "--column", "email"]) == 1


def test_main_rejects_missing_file(tmp_path):
    assert main([str(tmp_path / "nope.csv")]) == 1
