"""Tests for the pure conversion logic in scripts/csv_to_json.py."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from csv_to_json import convert_value, load_rows, rows_to_records  # noqa: E402
from csv_to_json import main  # noqa: E402


def test_convert_value_turns_integers_and_decimals_into_numbers():
    assert convert_value("42") == 42
    assert convert_value("-7") == -7
    assert convert_value("3.5") == 3.5


def test_convert_value_leaves_text_and_codes_as_strings():
    assert convert_value("Lahore") == "Lahore"
    assert convert_value("007") == "007"
    assert convert_value("2026-12-03") == "2026-12-03"
    assert convert_value("") == ""


def test_rows_to_records_keeps_strings_by_default():
    records = rows_to_records([{"name": "Ali", "age": "30"}])
    assert records == [{"name": "Ali", "age": "30"}]


def test_rows_to_records_converts_numbers_when_asked():
    records = rows_to_records([{"name": "Ali", "age": "30", "score": "9.5"}], numbers=True)
    assert records == [{"name": "Ali", "age": 30, "score": 9.5}]


def test_rows_to_records_blanks_missing_cells():
    records = rows_to_records([{"name": "Ali", "city": None}])
    assert records == [{"name": "Ali", "city": ""}]


def test_load_rows_reads_rows_and_skips_blank_lines(tmp_path):
    path = tmp_path / "items.csv"
    path.write_text("name,age\nAli,30\n\nSara,25\n", encoding="utf-8")
    assert load_rows(path) == [{"name": "Ali", "age": "30"}, {"name": "Sara", "age": "25"}]


def test_load_rows_rejects_header_only_file(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text("name,age\n", encoding="utf-8")
    with pytest.raises(ValueError, match="no data rows"):
        load_rows(path)


def test_main_writes_json_file_with_key_and_numbers(tmp_path):
    csv_path = tmp_path / "items.csv"
    csv_path.write_text("name,age\nAli,30\nSara,25\n", encoding="utf-8")
    out_path = tmp_path / "items.json"
    assert main([str(csv_path), "-o", str(out_path), "--numbers", "--key", "data"]) == 0
    data = json.loads(out_path.read_text(encoding="utf-8"))
    assert data == {"data": [{"name": "Ali", "age": 30}, {"name": "Sara", "age": 25}]}


def test_main_prints_to_stdout_without_output(tmp_path, capsys):
    csv_path = tmp_path / "items.csv"
    csv_path.write_text("name\nAli\n", encoding="utf-8")
    assert main([str(csv_path)]) == 0
    assert json.loads(capsys.readouterr().out) == [{"name": "Ali"}]


def test_main_returns_one_for_missing_file(tmp_path):
    assert main([str(tmp_path / "nope.csv"), "-o", str(tmp_path / "out.json")]) == 1
