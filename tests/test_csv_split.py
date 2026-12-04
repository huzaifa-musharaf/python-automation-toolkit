"""Tests for the splitting logic in scripts/csv_split.py."""

import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from csv_split import main, part_filename, split_rows, write_part  # noqa: E402


def sample_rows(count):
    return [{"name": f"person {i}", "city": "Lahore"} for i in range(count)]


def test_split_rows_exact_multiple():
    chunks = split_rows(sample_rows(6), 3)
    assert len(chunks) == 2
    assert [len(chunk) for chunk in chunks] == [3, 3]


def test_split_rows_leftover_goes_in_last_chunk():
    chunks = split_rows(sample_rows(7), 3)
    assert [len(chunk) for chunk in chunks] == [3, 3, 1]


def test_split_rows_chunk_bigger_than_rows():
    chunks = split_rows(sample_rows(2), 100)
    assert len(chunks) == 1
    assert len(chunks[0]) == 2


def test_split_rows_empty_input_gives_no_chunks():
    assert split_rows([], 10) == []


def test_split_rows_chunk_of_one():
    chunks = split_rows(sample_rows(3), 1)
    assert len(chunks) == 3
    assert chunks[0][0]["name"] == "person 0"


def test_split_rows_keeps_original_order():
    chunks = split_rows(sample_rows(5), 2)
    names = [row["name"] for chunk in chunks for row in chunk]
    assert names == [f"person {i}" for i in range(5)]


def test_part_filename_numbers_from_one_by_default():
    assert part_filename("chunk", 0) == "chunk_1.csv"
    assert part_filename("chunk", 1) == "chunk_2.csv"


def test_part_filename_respects_start_at():
    assert part_filename("chunk", 0, start_at=5) == "chunk_5.csv"
    assert part_filename("chunk", 1, start_at=5) == "chunk_6.csv"


def test_write_part_writes_header_then_rows(tmp_path):
    path = tmp_path / "part_1.csv"
    write_part(path, ["name", "city"], sample_rows(2))
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        assert reader.fieldnames == ["name", "city"]
        assert [row["name"] for row in reader] == ["person 0", "person 1"]


def test_main_splits_file_and_repeats_header(tmp_path, monkeypatch):
    source = tmp_path / "big.csv"
    with source.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["name", "city"])
        writer.writeheader()
        writer.writerows(sample_rows(5))
    monkeypatch.chdir(tmp_path)
    assert main([str(source), "--rows-per-file", "2"]) == 0
    part_1 = tmp_path / "big_part_1.csv"
    part_3 = tmp_path / "big_part_3.csv"
    assert part_1.is_file()
    assert part_3.is_file()
    with part_1.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        assert reader.fieldnames == ["name", "city"]
        assert len(list(reader)) == 2
    with part_3.open(newline="", encoding="utf-8") as fh:
        assert len(list(csv.DictReader(fh))) == 1


def test_main_with_output_prefix_and_start_at(tmp_path, monkeypatch):
    source = tmp_path / "big.csv"
    with source.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["name"])
        writer.writeheader()
        writer.writerows([{"name": row["name"]} for row in sample_rows(3)])
    monkeypatch.chdir(tmp_path)
    assert main([str(source), "--rows-per-file", "2",
                 "--output-prefix", "chunk", "--start-at", "10"]) == 0
    assert (tmp_path / "chunk_10.csv").is_file()
    assert (tmp_path / "chunk_11.csv").is_file()


def test_main_rejects_zero_rows_per_file(tmp_path):
    assert main([str(tmp_path / "big.csv"), "--rows-per-file", "0"]) == 1


def test_main_rejects_missing_input_file(tmp_path):
    assert main([str(tmp_path / "nope.csv")]) == 1


def test_main_rejects_file_without_header(tmp_path):
    source = tmp_path / "empty.csv"
    source.write_text("", encoding="utf-8")
    assert main([str(source)]) == 1
