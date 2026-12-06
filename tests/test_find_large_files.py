"""Tests for the find_large_files script."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import pytest

from find_large_files import (
    format_report,
    format_size,
    largest_files,
    parse_size,
)


def make_file(folder: Path, name: str, size: int) -> Path:
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)
    return path


def test_parse_size_plain_bytes():
    assert parse_size("1024") == 1024
    assert parse_size("0") == 0


def test_parse_size_suffixes():
    assert parse_size("1KB") == 1024
    assert parse_size("10MB") == 10 * 1024 * 1024
    assert parse_size("2GB") == 2 * 1024 ** 3
    assert parse_size("1.5KB") == 1536


def test_parse_size_bad_value():
    with pytest.raises(ValueError):
        parse_size("big")
    with pytest.raises(ValueError):
        parse_size("10XB")


def test_format_size_units():
    assert format_size(500) == "500 B"
    assert format_size(1024) == "1.0 KB"
    assert format_size(1536) == "1.5 KB"
    assert format_size(2 * 1024 * 1024) == "2.0 MB"


def test_largest_files_sorted_biggest_first(tmp_path):
    make_file(tmp_path, "small.txt", 10)
    make_file(tmp_path, "big.txt", 100)
    make_file(tmp_path, "mid.txt", 50)
    found = largest_files(tmp_path)
    assert [path.name for path, _ in found] == ["big.txt", "mid.txt", "small.txt"]


def test_largest_files_top_limit(tmp_path):
    for i in range(5):
        make_file(tmp_path, f"file{i}.txt", (i + 1) * 10)
    found = largest_files(tmp_path, top=2)
    assert len(found) == 2
    assert found[0][0].name == "file4.txt"


def test_largest_files_min_size(tmp_path):
    make_file(tmp_path, "tiny.txt", 10)
    make_file(tmp_path, "huge.txt", 5000)
    found = largest_files(tmp_path, min_size=1000)
    assert [path.name for path, _ in found] == ["huge.txt"]


def test_largest_files_extension_filter(tmp_path):
    make_file(tmp_path, "video.mp4", 100)
    make_file(tmp_path, "notes.txt", 200)
    found = largest_files(tmp_path, extensions=[".mp4"])
    assert [path.name for path, _ in found] == ["video.mp4"]


def test_largest_files_extension_filter_case_insensitive(tmp_path):
    make_file(tmp_path, "photo.JPG", 100)
    make_file(tmp_path, "doc.txt", 50)
    found = largest_files(tmp_path, extensions=["jpg"])
    assert [path.name for path, _ in found] == ["photo.JPG"]


def test_largest_files_includes_subfolders(tmp_path):
    make_file(tmp_path, "top.txt", 10)
    make_file(tmp_path / "inner", "deep.txt", 100)
    found = largest_files(tmp_path)
    assert [path.name for path, _ in found] == ["deep.txt", "top.txt"]


def test_format_report_shows_total(tmp_path):
    files = [(tmp_path / "a.txt", 1024), (tmp_path / "b.txt", 2048)]
    report = format_report(files)
    assert "1.0 KB" in report
    assert "2.0 KB" in report
    assert "Total: 3.0 KB in 2 file(s)" in report
