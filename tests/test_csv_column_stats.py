"""Tests for scripts/csv_column_stats.py."""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from csv_column_stats import column_stats, format_summary, main, parse_number


def write_csv(path, headers, rows):
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)


def test_parse_number_accepts_integers_decimals_and_negatives():
    assert parse_number("42") == 42.0
    assert parse_number(" 3.5 ") == 3.5
    assert parse_number("-7") == -7.0


def test_parse_number_rejects_words_and_blanks():
    assert parse_number("hello") is None
    assert parse_number("") is None
    assert parse_number("   ") is None


def test_numeric_column_reports_count_min_max_mean():
    headers = ["city", "amount"]
    rows = [
        {"city": "Lahore", "amount": "10"},
        {"city": "Karachi", "amount": "20"},
        {"city": "Lahore", "amount": "30"},
    ]
    stats = column_stats(headers, rows)
    amount = [item for item in stats if item["column"] == "amount"][0]
    assert amount == {
        "column": "amount",
        "kind": "numeric",
        "count": "3",
        "min": "10.0",
        "max": "30.0",
        "mean": "20.0",
    }


def test_text_column_reports_non_empty_count_only():
    headers = ["city", "amount"]
    rows = [
        {"city": "Lahore", "amount": "10"},
        {"city": "", "amount": "20"},
        {"city": "Karachi", "amount": "30"},
    ]
    stats = column_stats(headers, rows)
    city = [item for item in stats if item["column"] == "city"][0]
    assert city["kind"] == "text"
    assert city["count"] == "2"
    assert city["min"] == ""


def test_empty_cells_are_ignored_not_zero():
    headers = ["amount"]
    rows = [{"amount": "10"}, {"amount": ""}, {"amount": "20"}]
    stats = column_stats(headers, rows)
    assert stats[0]["count"] == "2"
    assert stats[0]["mean"] == "15.0"


def test_mixed_column_is_reported_as_text():
    headers = ["amount"]
    rows = [{"amount": "10"}, {"amount": "twenty"}, {"amount": "30"}]
    stats = column_stats(headers, rows)
    assert stats[0]["kind"] == "text"
    assert stats[0]["count"] == "3"


def test_wanted_columns_limits_the_output():
    headers = ["city", "amount", "quantity"]
    rows = [{"city": "Lahore", "amount": "10", "quantity": "2"}]
    stats = column_stats(headers, rows, wanted=["amount"])
    assert [item["column"] for item in stats] == ["amount"]


def test_format_summary_reads_clearly():
    stats = [
        {"column": "amount", "kind": "numeric", "count": "3",
         "min": "10.0", "max": "30.0", "mean": "20.0"},
        {"column": "city", "kind": "text", "count": "2",
         "min": "", "max": "", "mean": ""},
    ]
    text = format_summary(stats)
    assert "amount: 3 values, min 10.0, max 30.0, mean 20.0" in text
    assert "city: text, 2 non-empty values" in text


def test_main_prints_summary_and_writes_output_csv(tmp_path, capsys):
    source = tmp_path / "sales.csv"
    write_csv(source, ["city", "amount"], [
        {"city": "Lahore", "amount": "10"},
        {"city": "Karachi", "amount": "20"},
    ])
    output = tmp_path / "stats.csv"
    assert main([str(source), "-o", str(output)]) == 0
    printed = capsys.readouterr().out
    assert "amount: 2 values, min 10.0, max 20.0, mean 15.0" in printed
    with output.open(newline="", encoding="utf-8") as fh:
        saved = list(csv.DictReader(fh))
    assert saved[1]["column"] == "amount"
    assert saved[1]["mean"] == "15.0"


def test_main_rejects_unknown_column(tmp_path, capsys):
    source = tmp_path / "sales.csv"
    write_csv(source, ["city", "amount"], [{"city": "Lahore", "amount": "10"}])
    assert main([str(source), "--columns", "nope"]) == 1
    assert "unknown column" in capsys.readouterr().err


def test_main_rejects_missing_file(capsys):
    assert main(["does_not_exist.csv"]) == 1
    assert "not found" in capsys.readouterr().err
